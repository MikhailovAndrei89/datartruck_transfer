import unittest
from unittest.mock import MagicMock, patch

from datartruck_transfer import OrienteldAPIError, OrienteldClient


def make_response(status_code=200, json_data=None, has_content=True):
    response = MagicMock()
    response.status_code = status_code
    response.content = b"x" if has_content else b""
    response.json.return_value = json_data
    return response


class OrienteldClientTest(unittest.TestCase):
    def setUp(self):
        self.client = OrienteldClient()

    @patch("requests.Session.request")
    def test_authenticate_sends_credentials_and_stores_token(self, mock_request):
        mock_request.return_value = make_response(201, {"accessToken": "tok-123"})

        token = self.client.authenticate("alice", "secret", company="42")

        self.assertEqual(token, "tok-123")
        self.assertEqual(self.client.access_token, "tok-123")
        args, kwargs = mock_request.call_args
        self.assertEqual(args[0], "POST")
        self.assertEqual(args[1], "https://openapi.orienteld.com/api/authentication")
        self.assertEqual(kwargs["json"], {"user": "alice", "password": "secret", "company": "42"})
        self.assertNotIn("Authorization", kwargs["headers"])

    @patch("requests.Session.request")
    def test_authenticated_request_sends_bearer_header(self, mock_request):
        mock_request.return_value = make_response(200, {"id": 1, "name": "Acme"})
        self.client._access_token = "tok-123"

        company = self.client.get_company(1)

        self.assertEqual(company, {"id": 1, "name": "Acme"})
        _, kwargs = mock_request.call_args
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer tok-123")

    def test_request_without_authentication_raises(self):
        with self.assertRaises(RuntimeError):
            self.client.get_company(1)

    @patch("requests.Session.request")
    def test_get_drivers_uses_pagination_params_and_unwraps_data(self, mock_request):
        mock_request.return_value = make_response(200, {"data": [{"id": 1}, {"id": 2}]})
        self.client._access_token = "tok-123"

        drivers = self.client.get_drivers(skip=10, limit=5)

        self.assertEqual(drivers, [{"id": 1}, {"id": 2}])
        _, kwargs = mock_request.call_args
        self.assertEqual(kwargs["params"], {"skip": 10, "limit": 5})

    @patch("requests.Session.request")
    def test_get_latest_vehicle_statuses_uses_camel_case_param(self, mock_request):
        mock_request.return_value = make_response(200, {"data": []})
        self.client._access_token = "tok-123"

        self.client.get_latest_vehicle_statuses(vehicle_id=99, skip=0, limit=10)

        _, kwargs = mock_request.call_args
        self.assertEqual(kwargs["params"], {"skip": 0, "limit": 10, "vehicleId": 99})

    @patch("requests.Session.request")
    def test_error_response_raises_orienteld_api_error(self, mock_request):
        mock_request.return_value = make_response(
            422, {"detail": [{"loc": ["query", "limit"], "msg": "bad", "type": "value_error"}]}
        )
        self.client._access_token = "tok-123"

        with self.assertRaises(OrienteldAPIError) as ctx:
            self.client.get_vehicles()

        self.assertEqual(ctx.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
