"""DRF authn/authz tied to Cursor viewer identity."""
from __future__ import annotations

from rest_framework.authentication import BaseAuthentication
from rest_framework.permissions import BasePermission

from apps.common.identity import CursorViewer, resolve_identity


class CursorIdentityAuthentication(BaseAuthentication):
    """Authenticate DRF requests using the Cursor viewer identity."""

    def authenticate(self, request):
        django_request = getattr(request, "_request", request)
        identity = resolve_identity(django_request)
        if not identity.get("verified"):
            return None
        return (CursorViewer(identity), identity)

    def authenticate_header(self, request):
        return "Bearer"


class IsCursorAuthenticated(BasePermission):
    message = "Authentication required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        return bool(user and getattr(user, "is_authenticated", False))
