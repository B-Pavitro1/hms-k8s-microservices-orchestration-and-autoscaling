from django.contrib.auth import get_user_model
from django.test import Client, TestCase


class PortalSmokeTests(TestCase):
    def setUp(self):
        self.client = Client()
        User = get_user_model()
        self.user = User.objects.create_user(username="clinician", password="ClinicianPassword!123")

    def test_home_redirects_to_login_when_unauthenticated(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp["Location"])

    def test_authenticated_home_and_orchestration(self):
        self.client.force_login(self.user)
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "MedScale HMS")

        orch = self.client.get("/orchestration/?env=production")
        self.assertEqual(orch.status_code, 200)
        self.assertContains(orch, "hms-production")

    def test_healthz_and_readyz_public(self):
        resp = self.client.get("/healthz")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

        ready = self.client.get("/readyz")
        self.assertEqual(ready.status_code, 200)
        self.assertEqual(ready.json()["status"], "ready")

    def test_authenticated_operator_can_read_metrics(self):
        self.client.force_login(self.user)
        resp = self.client.get("/metrics")
        self.assertEqual(resp.status_code, 200)
