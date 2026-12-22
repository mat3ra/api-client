import json
from unittest import mock

from mat3ra.api_client.endpoints.materials import MaterialEndpoints
from tests.py.unit.entity import TEST_ENTITY_ID, EntityEndpointsUnitTest

ENDPOINT_NAME = "materials"


class EndpointMaterialsUnitTest(EntityEndpointsUnitTest):
    """
    Class for testing materials endpoint.
    """

    def __init__(self, *args, **kwargs):
        super(EndpointMaterialsUnitTest, self).__init__(*args, **kwargs)
        self.endpoint_name = ENDPOINT_NAME
        self.endpoints = MaterialEndpoints(self.host, self.port, self.account_id, self.auth_token)

    @mock.patch("requests.sessions.Session.request")
    def test_list(self, mock_request):
        self.list(mock_request)

    @mock.patch("requests.sessions.Session.request")
    def test_get(self, mock_request):
        self.get(mock_request)

    @mock.patch("requests.sessions.Session.request")
    def test_create(self, mock_request):
        self.create(mock_request)

    @mock.patch("requests.sessions.Session.request")
    def test_delete(self, mock_request):
        self.create(mock_request)

    @mock.patch("requests.sessions.Session.request")
    def test_get_page_url(self, mock_request):
        material = {"_id": TEST_ENTITY_ID, "owner": {"slug": "seminar"}}
        mock_request.return_value = self.mock_response(json.dumps({"status": "success", "data": material}))
        page_url = f"https://{self.host}:{self.port}/seminar/materials/{TEST_ENTITY_ID}"
        self.assertEqual(self.endpoints.get_page_url(TEST_ENTITY_ID), page_url)
