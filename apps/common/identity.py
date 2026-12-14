"""Resolve the signed-in Cursor viewer for portal and API requests.

On the published host, private/team apps receive a short-lived identity JWT.
Locally (no CURSOR_APP_ID / VERCEL), a simulated viewer is used so the portal
works in development without a real sign-in header. That simulated viewer
mirrors cursor/identity.dev.js and is never trusted in production.
"""
from __future__ import annotations

import os
import time
from functools import wraps
from typing import Any

from django.contrib.auth.models import AnonymousUser
from django.http import HttpRequest, HttpResponse, JsonResponse

# Mirrors cursor/identity.dev.js — invented local viewer only.
_DEV_VIEWER = {
    "sub": "user:dev",
    "email": "dev@example.com",
    "name": "Dev Viewer",
    "kind": "person",
    "app_visibility": "private",
}


def _verify_jwt(token: str) -> dict[str, Any] | None:
    """Verify RS256 Cursor identity JWT when running on the published host."""
    try:
        import jwt
        from jwt import PyJWKClient
    except ImportError:
        return None

    app_id = os.environ.get("CURSOR_APP_ID", "").strip()
    issuer = os.environ.get("CURSOR_APP_IDENTITY_ISSUER", "").strip()
    if not app_id or not issuer:
        return None
    try:
        jwks = PyJWKClient(f"{issuer.rstrip('/')}/keys", cache_keys=True)
        key = jwks.get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            key.key,
            algorithms=["RS256"],
            audience=app_id,
            issuer=issuer,
            options={"require": ["exp", "sub", "iss", "aud"]},
        )
    except Exception:  # noqa: BLE001
        return None


def resolve_identity(request: HttpRequest) -> dict[str, Any]:
    """Return a verified viewer dict or {verified: False, reason: ...}."""
    header = request.headers.get("x-cursor-identity-v2") or request.headers.get("x-cursor-identity")
    on_platform = bool(os.environ.get("CURSOR_APP_ID", "").strip() or os.environ.get("VERCEL"))

    if header:
        claims = _verify_jwt(header)
        if not claims:
            return {"verified": False, "reason": "invalid_token"}
        return {
            "verified": True,
            "sub": claims.get("sub", ""),
            "email": claims.get("email", ""),
            "name": claims.get("name", ""),
            "kind": claims.get("kind", "person"),
            "app_visibility": claims.get("app_visibility", ""),
            "simulated": False,
            "expires_at": claims.get("exp"),
        }

    if not on_platform:
        return {
            "verified": True,
            "sub": _DEV_VIEWER["sub"],
            "email": _DEV_VIEWER["email"],
            "name": _DEV_VIEWER["name"],
            "kind": _DEV_VIEWER["kind"],
            "app_visibility": _DEV_VIEWER["app_visibility"],
            "simulated": True,
            "expires_at": int(time.time()) + 3600,
        }

    return {"verified": False, "reason": "missing_header"}


class CursorViewer(AnonymousUser):
    """Authenticated stand-in bound to a Cursor identity subject."""

    def __init__(self, identity: dict[str, Any]):
        super().__init__()
        self.identity = identity
        self.username = identity.get("sub") or "cursor-viewer"
        self.email = identity.get("email") or ""

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_username(self):
        return self.username


def require_viewer(view):
    """Decorator for HTML dashboard views — requires a verified Cursor viewer."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        identity = resolve_identity(request)
        if not identity.get("verified"):
            wants_json = "application/json" in (request.headers.get("Accept") or "")
            body = {"detail": "Authentication required.", "reason": identity.get("reason")}
            if wants_json or request.path.startswith("/api/"):
                return JsonResponse(body, status=401)
            return HttpResponse(
                "<!doctype html><html><body><h1>Sign-in required</h1>"
                "<p>Open this app while signed in to Cursor.</p></body></html>",
                status=401,
                content_type="text/html",
            )
        request.viewer = identity
        request.user = CursorViewer(identity)
        response = view(request, *args, **kwargs)
        if hasattr(response, "__setitem__"):
            response["Cache-Control"] = "private, no-store"
        return response

    return wrapper
