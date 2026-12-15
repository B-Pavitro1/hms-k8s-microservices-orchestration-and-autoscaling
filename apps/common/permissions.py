"""DRF authentication and permission classes for Medeepovi HMS."""
from __future__ import annotations

from rest_framework.authentication import BaseAuthentication
from rest_framework.permissions import BasePermission

from apps.common.identity import (
    ServicePrincipal,
    verify_bearer_jwt,
    verify_internal_service_token,
)
from django.contrib.auth import get_user_model


class HMSJWTAuthentication(BaseAuthentication):
    """Authenticate DRF requests using Bearer JWT or X-Internal-Service-Token."""

    def authenticate(self, request):
        django_request = getattr(request, "_request", request)

        auth_header = (django_request.headers.get("Authorization") or "").strip()
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()
            claims = verify_bearer_jwt(token)
            if not claims:
                return None
            UserModel = get_user_model()
            user = UserModel.objects.filter(username=claims["sub"]).first()
            if user and user.is_active:
                return (user, claims)
            return (
                ServicePrincipal(
                    subject=claims["sub"],
                    email=claims.get("email", ""),
                    role=claims.get("role", "operator"),
                ),
                claims,
            )

        service_name = verify_internal_service_token(django_request)
        if service_name:
            return (
                ServicePrincipal(subject=f"svc:{service_name}", role="service", is_service=True),
                {"service": service_name},
            )

        return None

    def authenticate_header(self, request):
        return "Bearer"


class IsHMSAuthenticated(BasePermission):
    message = "Authentication credentials were not provided."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        return bool(user and getattr(user, "is_authenticated", False))
