import os
from unittest import mock

from django.test import Client, TestCase, override_settings


class IdentityGateTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_local_simulated_viewer_can_read_api(self):
        resp = self.client.get("/api/doctors/")
        self.assertEqual(resp.status_code, 200)

    @mock.patch.dict(os.environ, {"CURSOR_APP_ID": "app_test", "VERCEL": "1"}, clear=False)
    def test_platform_without_header_is_unauthorized(self):
        resp = self.client.get("/api/patients/")
        self.assertEqual(resp.status_code, 401)

    @mock.patch.dict(os.environ, {"CURSOR_APP_ID": "app_test", "VERCEL": "1"}, clear=False)
    def test_platform_metrics_without_auth_denied(self):
        resp = self.client.get("/metrics")
        self.assertEqual(resp.status_code, 401)
