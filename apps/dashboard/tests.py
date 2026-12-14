from django.test import Client, TestCase


class PortalSmokeTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_home(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "MedScale HMS")

    def test_orchestration(self):
        resp = self.client.get("/orchestration/?env=production")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "hms-production")

    def test_healthz(self):
        resp = self.client.get("/healthz")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")
