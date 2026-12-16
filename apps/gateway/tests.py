import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import Client, RequestFactory, TestCase, override_settings

from apps.gateway.views import proxy_to_service


class GatewayTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.factory = RequestFactory()
        User = get_user_model()
        self.user = User.objects.create_user(username="gw_user", password="GwPassword!123")
        self.client.force_login(self.user)

    def test_local_overview(self):
        resp = self.client.get("/api/gateway/overview/")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["mode"], "local")
        self.assertIn("medicines", body)
        self.assertIn("lab_orders", body)
        self.assertIn("staff", body)

    @override_settings(LOCAL_DATA_MODE=False)
    @mock.patch.dict(os.environ, {"INTERNAL_SERVICE_TOKEN": "gw-internal-secret"}, clear=False)
    @mock.patch("apps.gateway.views.requests.get")
    def test_microservices_overview_forwards_internal_token(self, mock_get):
        mock_resp = mock.MagicMock(status_code=200)
        mock_resp.json.return_value = {"count": 4}
        mock_get.return_value = mock_resp

        resp = self.client.get("/api/gateway/overview/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["mode"], "microservices")
        self.assertEqual(resp.json()["patients"], 4)
        self.assertIn("pharmacy", resp.json()["services"])
        self.assertIn("lab", resp.json()["services"])
        self.assertIn("hr", resp.json()["services"])
        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs["headers"]["X-Internal-Service-Token"], "gw-internal-secret")

    @mock.patch.dict(os.environ, {"INTERNAL_SERVICE_TOKEN": "gw-internal-secret"}, clear=False)
    @mock.patch("apps.gateway.views.requests.request")
    def test_proxy_to_service_forwards_method_query_and_headers(self, mock_req):
        mock_req.return_value = mock.MagicMock(
            status_code=200,
            content=b'{"count": 2}',
            headers={"Content-Type": "application/json"},
        )
        req = self.factory.get(
            "/api/medicines/?search=para",
            HTTP_AUTHORIZATION="Bearer demo-token",
        )
        req.user = self.user
        resp = proxy_to_service(req, service="pharmacy")
        self.assertEqual(resp.status_code, 200)
        _, kwargs = mock_req.call_args
        self.assertEqual(kwargs["method"], "GET")
        self.assertEqual(kwargs["url"], "http://pharmacy-service:8000/api/medicines/?search=para")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer demo-token")
        self.assertEqual(kwargs["headers"]["X-Internal-Service-Token"], "gw-internal-secret")
