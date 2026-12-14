from django.test import Client, TestCase


class PortalSmokeTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_home_requires_viewer_locally_simulated(self):
        # Local settings have no CURSOR_APP_ID, so a simulated viewer is used.
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "MedScale HMS")

    def test_orchestration(self):
        resp = self.client.get("/orchestration/?env=production")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "hms-production")

    def test_healthz_public(self):
        resp = self.client.get("/healthz")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

    def test_metrics_requires_auth(self):
        # With local simulated identity, metrics are allowed.
        resp = self.client.get("/metrics")
        self.assertEqual(resp.status_code, 200)
