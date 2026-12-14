import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import Client, TestCase


class AuthAndMetricsTests(TestCase):
    def setUp(self):
        self.client = Client()
        User = get_user_model()
        self.user = User.objects.create_user(username="ops", password="StrongPassword!123")

    def test_unauthenticated_api_is_rejected(self):
        resp = self.client.get("/api/doctors/")
        self.assertEqual(resp.status_code, 401)

    def test_obtain_jwt_token_and_access_api(self):
        token_resp = self.client.post(
            "/api/auth/token/",
            {"username": "ops", "password": "StrongPassword!123"},
            content_type="application/json",
        )
        self.assertEqual(token_resp.status_code, 200)
        token = token_resp.json()["access_token"]

        api_resp = self.client.get("/api/doctors/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(api_resp.status_code, 200)

    @mock.patch.dict(os.environ, {"INTERNAL_SERVICE_TOKEN": "svc-secret"}, clear=False)
    def test_internal_service_token_authenticates(self):
        resp = self.client.get(
            "/api/patients/",
            HTTP_X_INTERNAL_SERVICE_TOKEN="svc-secret",
            HTTP_X_SERVICE_NAME="api-gateway",
        )
        self.assertEqual(resp.status_code, 200)

    @mock.patch.dict(os.environ, {"METRICS_SCRAPE_TOKEN": "prom-secret"}, clear=False)
    def test_metrics_requires_auth_or_scrape_token(self):
        unauth = self.client.get("/metrics")
        self.assertEqual(unauth.status_code, 401)

        with_header = self.client.get("/metrics", HTTP_X_METRICS_TOKEN="prom-secret")
        self.assertEqual(with_header.status_code, 200)

        with_bearer = self.client.get("/metrics", HTTP_AUTHORIZATION="Bearer prom-secret")
        self.assertEqual(with_bearer.status_code, 200)
