"""Authentication, role resolution, and RBAC helpers for Medeepovi HMS."""
from __future__ import annotations

import hmac
import os
import time
from functools import wraps
from typing import Any
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.http import HttpRequest, JsonResponse
from django.shortcuts import redirect, render


class ServicePrincipal(AnonymousUser):
    """Authenticated principal representing an internal microservice or JWT subject."""

    def __init__(self, subject: str, email: str = "", role: str = "admin", is_service: bool = False):
        super().__init__()
        self.username = subject
        self.email = email
        self.role = role
        self.is_service = is_service

    @property
    def is_authenticated(self) -> bool:
        return True

    @property
    def is_anonymous(self) -> bool:
        return False

    def get_username(self) -> str:
        return self.username


def _jwt_secret() -> str:
    return (os.environ.get("HMS_JWT_SECRET") or settings.SECRET_KEY or "").strip()


def get_user_role(user) -> str | None:
    """Return the normalized HMS role for an authenticated user."""
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    if getattr(user, "is_superuser", False):
        return "admin"
    if isinstance(user, ServicePrincipal):
        return user.role or "admin"

    from apps.hr.models import StaffMember
    from apps.patients.models import Patient

    staff = StaffMember.objects.filter(user_id=getattr(user, "id", None)).first()
    if staff:
        return staff.role

    if Patient.objects.filter(user_id=getattr(user, "id", None)).exists():
        return "patient"

    if getattr(user, "is_staff", False):
        return "admin"
    return "patient"


def get_role_home_url_name(role: str | None) -> str:
    return {
        "admin": "home",
        "patient": "patient-portal",
        "doctor": "doctor-portal",
        "receptionist": "receptionist-portal",
        "pharmacist": "pharmacist-portal",
        "hr": "hr-portal",
        "lab_assistant": "lab-portal",
        "nurse": "staff-portal",
        "worker": "staff-portal",
    }.get(role or "", "home")


def issue_access_token(user, ttl_seconds: int = 3600) -> str:
    """Issue a signed HS256 JWT for an authenticated Django user."""
    import jwt

    now = int(time.time())
    role = get_user_role(user) or "patient"
    payload = {
        "sub": user.get_username(),
        "email": getattr(user, "email", "") or "",
        "role": role,
        "iss": getattr(settings, "JWT_ISSUER", "medeepovi-hms"),
        "aud": getattr(settings, "JWT_AUDIENCE", "hms-services"),
        "iat": now,
        "exp": now + ttl_seconds,
    }
    return jwt.encode(payload, _jwt_secret(), algorithm="HS256")


def verify_bearer_jwt(token: str) -> dict[str, Any] | None:
    """Verify an incoming Bearer JWT (OIDC RS256 JWKS when configured, else local HS256)."""
    try:
        import jwt
        from jwt import PyJWKClient
    except ImportError:
        return None

    jwks_url = os.environ.get("OIDC_JWKS_URL", "").strip()
    audience = os.environ.get("OIDC_AUDIENCE", getattr(settings, "JWT_AUDIENCE", "hms-services")).strip()
    issuer = os.environ.get("OIDC_ISSUER", getattr(settings, "JWT_ISSUER", "medeepovi-hms")).strip()

    try:
        if jwks_url:
            jwks = PyJWKClient(jwks_url, cache_keys=True)
            signing_key = jwks.get_signing_key_from_jwt(token)
            return jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=audience,
                issuer=issuer,
                options={"require": ["exp", "sub", "iss", "aud"]},
            )
        secret = _jwt_secret()
        if not secret:
            return None
        return jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            audience=audience,
            issuer=issuer,
            options={"require": ["exp", "sub"]},
        )
    except Exception:  # noqa: BLE001
        return None


def verify_internal_service_token(request: HttpRequest) -> str | None:
    """Validate X-Internal-Service-Token for service-to-service calls."""
    expected = os.environ.get("INTERNAL_SERVICE_TOKEN", "").strip()
    provided = (request.headers.get("X-Internal-Service-Token") or "").strip()
    if expected and provided and hmac.compare_digest(provided, expected):
        caller = (request.headers.get("X-Service-Name") or "internal-service").strip()
        return caller
    return None


def resolve_request_user(request: HttpRequest):
    """Resolve authenticated Django user, Bearer JWT principal, or internal service principal."""
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False):
        return user

    auth_header = (request.headers.get("Authorization") or "").strip()
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        claims = verify_bearer_jwt(token)
        if claims:
            UserModel = get_user_model()
            existing = UserModel.objects.filter(username=claims["sub"]).first()
            if existing and existing.is_active:
                return existing
            return ServicePrincipal(
                subject=claims["sub"],
                email=claims.get("email", ""),
                role=claims.get("role", "admin"),
            )

    service_name = verify_internal_service_token(request)
    if service_name:
        return ServicePrincipal(subject=f"svc:{service_name}", role="service", is_service=True)

    return None


def require_role(*allowed_roles: str):
    """Decorator enforcing authentication and RBAC; admin/superuser always has full access."""

    def decorator(view):
        @wraps(view)
        def wrapper(request: HttpRequest, *args, **kwargs):
            principal = resolve_request_user(request)
            if principal is None:
                wants_json = "application/json" in (request.headers.get("Accept") or "")
                if wants_json or request.path.startswith("/api/"):
                    return JsonResponse(
                        {"detail": "Authentication credentials were not provided."}, status=401
                    )
                login_url = getattr(settings, "LOGIN_URL", "/login/")
                return redirect(f"{login_url}?next={quote(request.get_full_path())}")

            request.user = principal
            role = get_user_role(principal)
            request.hms_role = role

            is_admin = role == "admin" or getattr(principal, "is_superuser", False) or getattr(
                principal, "is_service", False
            )
            if allowed_roles and not is_admin and role not in allowed_roles:
                wants_json = "application/json" in (request.headers.get("Accept") or "")
                if wants_json or request.path.startswith("/api/"):
                    return JsonResponse(
                        {"detail": "You do not have permission to access this module."}, status=403
                    )
                return render(
                    request,
                    "dashboard/forbidden.html",
                    {"required_roles": allowed_roles, "current_role": role},
                    status=403,
                )

            response = view(request, *args, **kwargs)
            if hasattr(response, "__setitem__"):
                response["Cache-Control"] = "private, no-store"
            return response

        return wrapper

    return decorator


def require_operator(view):
    """Allow any authenticated HMS user (admin, staff, or patient)."""
    return require_role()(view)
