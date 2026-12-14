"""Authentication token endpoint for API clients."""
from __future__ import annotations

from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.common.identity import issue_access_token


@api_view(["POST"])
@permission_classes([AllowAny])
def obtain_jwt_token(request):
    """Exchange Django username/password for a short-lived Bearer JWT."""
    username = (request.data.get("username") or "").strip()
    password = request.data.get("password") or ""
    if not username or not password:
        return Response(
            {"detail": "Both username and password are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = authenticate(request=getattr(request, "_request", request), username=username, password=password)
    if user is None or not user.is_active:
        return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)

    ttl = 3600
    token = issue_access_token(user, ttl_seconds=ttl)
    return Response(
        {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": ttl,
            "username": user.get_username(),
        }
    )
