import json
from unittest import mock

from mat3ra.api_client.endpoints.charges import ChargeEndpoints
from tests.py.unit.entity import EntityEndpointsUnitTest

ENDPOINT_NAME = "charges"
CLUSTER_JOB_ID = "1234.master"
MOCK_CHARGE = {"_id": "chargeId", "jid": CLUSTER_JOB_ID}


class EndpointChargesUnitTest(EntityEndpointsUnitTest):
    """
    Class for testing charges endpoint.
    """

    def __init__(self, *args, **kwargs):
        super(EndpointChargesUnitTest, self).__init__(*args, **kwargs)
        self.endpoint_name = ENDPOINT_NAME
        self.endpoints = ChargeEndpoints(self.host, self.port, self.account_id, self.auth_token)

    @mock.patch("requests.sessions.Session.request")
    def test_get_by_job(self, mock_request):
        mock_request.return_value = self.mock_response(json.dumps({"status": "success", "data": [MOCK_CHARGE]}))

        charge = self.endpoints.get_by_job(CLUSTER_JOB_ID)

        self.assertEqual(charge, MOCK_CHARGE)
        self.assertEqual(mock_request.call_args[1]["url"], self.base_url)
        self.assertEqual(json.loads(mock_request.call_args[1]["params"]["query"]), {"jid": CLUSTER_JOB_ID})
