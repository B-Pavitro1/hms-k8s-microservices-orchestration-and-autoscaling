from django.conf import settings

from apps.common.identity import get_role_home_url_name, get_user_role


def app_context(request):
    user = getattr(request, "user", None)
    role = get_user_role(user) if getattr(user, "is_authenticated", False) else None
    return {
        "APP_ENV": settings.APP_ENV,
        "DJANGO_SERVICE": settings.DJANGO_SERVICE,
        "APP_NAME": "Medeepovi HMS",
        "APP_TAGLINE": "Hospital Operations & Microservices Platform",
        "USER_ROLE": role,
        "IS_HMS_ADMIN": role == "admin",
        "ROLE_HOME_URL": get_role_home_url_name(role),
    }
