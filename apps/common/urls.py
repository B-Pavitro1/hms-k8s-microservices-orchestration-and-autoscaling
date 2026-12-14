from django.urls import path

from apps.common.views import obtain_jwt_token

urlpatterns = [
    path("token/", obtain_jwt_token, name="auth-token"),
]
