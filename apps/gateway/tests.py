import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings


class GatewayTests(TestCase):
    def setUp(self):
        self.client = Client()
        User = get_user_model()
        self.user = User.objects.create_user(username="gw_user", password="GwPassword!123")
        self.client.force_login(self.user)

    def test_local_overview(self):
        resp = self.client.get("/api/gateway/overview/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["mode"], "local")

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
        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs["headers"]["X-Internal-Service-Token"], "gw-internal-secret")
