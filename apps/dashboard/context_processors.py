from django.conf import settings


def app_context(request):
    return {
        "APP_ENV": settings.APP_ENV,
        "DJANGO_SERVICE": settings.DJANGO_SERVICE,
        "APP_NAME": "MedScale HMS",
        "APP_TAGLINE": "Kubernetes Microservices Orchestration & Autoscaling",
    }
