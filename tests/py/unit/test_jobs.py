import json
from unittest import mock

from mat3ra.api_client.endpoints.jobs import JobEndpoints
from mat3ra.api_client.exceptions import APIError
from tests.py.unit.entity import TEST_ENTITY_ID, EntityEndpointsUnitTest

ENDPOINT_NAME = "jobs"
WORKFLOW = {"_id": "workflowId", "name": "Total Energy", "subworkflows": [{"name": "scf", "units": []}]}
JOB = {
    "_id": TEST_ENTITY_ID,
    "owner": {"slug": "seminar"},
    "_project": {"slug": "seminar-default"},
    "_material": {"_id": "materialId"},
    "workflow": {"name": "NWChem Frequency"},
    "compute": {"cluster": {"fqdn": "cluster-001"}, "queue": "D", "nodes": 1, "ppn": 2, "timeLimit": "01:00:00"},
}
MULTI_MATERIAL_JOB = {
    **{key: value for key, value in JOB.items() if key != "_material"},
    "_materials": [{"_id": "materialId"}],
}
FILES = [{"path": "pw_scf.out.1", "signedUrl": "https://f/1"}, {"path": "pw_scf.out", "signedUrl": "https://f/out"}]


class EndpointJobsUnitTest(EntityEndpointsUnitTest):
    """
    Class for testing jobs endpoint.
    """

    def __init__(self, *args, **kwargs):
        super(EndpointJobsUnitTest, self).__init__(*args, **kwargs)
        self.endpoint_name = ENDPOINT_NAME
        self.endpoints = JobEndpoints(self.host, self.port, self.account_id, self.auth_token)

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
    def test_error_status_raises_api_error(self, mock_request):
        error_response = {"status": "error", "data": {"message": "Job not found"}}
        mock_request.return_value = self.mock_response(json.dumps(error_response))
        with self.assertRaisesRegex(APIError, "Job not found"):
            self.endpoints.get(TEST_ENTITY_ID)

    def respond(self, mock_request, *data):
        responses = [json.dumps({"status": "success", "data": item}) for item in data]
        mock_request.side_effect = [self.mock_response(response) for response in responses]

    @mock.patch("requests.sessions.Session.request")
    def test_create_embeds_a_workflow_given_by_id(self, mock_request):
        self.respond(mock_request, WORKFLOW, {"_id": "job"})
        config = {"name": "job", "workflow": {"_id": WORKFLOW["_id"]}}

        self.assertEqual(self.endpoints.create(config), {"_id": "job"})

        fetch, create = mock_request.call_args_list
        self.assertEqual(fetch[1]["method"], "get")
        self.assertEqual(
            fetch[1]["url"], f"https://{self.host}:{self.port}/api/{self.version}/workflows/{WORKFLOW['_id']}"
        )
        self.assertEqual(create[1]["url"], f"{self.base_url}/create")
        self.assertEqual(json.loads(create[1]["data"]), {"name": "job", "workflow": WORKFLOW})
        self.assertEqual(config["workflow"], {"_id": WORKFLOW["_id"]})

    @mock.patch("requests.sessions.Session.request")
    def test_create_leaves_a_full_workflow_alone(self, mock_request):
        self.respond(mock_request, {"_id": "job"})

        self.endpoints.create({"name": "job", "workflow": WORKFLOW})

        self.assertEqual(mock_request.call_count, 1)
        self.assertEqual(json.loads(mock_request.call_args[1]["data"])["workflow"], WORKFLOW)

    @mock.patch("requests.sessions.Session.request")
    def test_create_without_a_workflow_fetches_nothing(self, mock_request):
        self.respond(mock_request, {"_id": "job"})

        self.endpoints.create({"name": "job"}, owner_id="owner")

        self.assertEqual(mock_request.call_count, 1)
        self.assertEqual(json.loads(mock_request.call_args[1]["data"]), {"name": "job", "owner": {"_id": "owner"}})

    @mock.patch("requests.sessions.Session.request")
    def test_create_by_ids_embeds_the_workflow(self, mock_request):
        self.respond(mock_request, WORKFLOW, {"_id": "job"})

        jobs = self.endpoints.create_by_ids(
            [{"_id": "material", "formula": "Si"}], WORKFLOW["_id"], "project", "prefix", owner_id="owner"
        )

        self.assertEqual(jobs, [{"_id": "job"}])
        self.assertEqual(json.loads(mock_request.call_args[1]["data"])["workflow"], WORKFLOW)

    @mock.patch("requests.sessions.Session.request")
    def test_purge_posts_to_purge_route(self, mock_request):
        self.respond(mock_request, {})
        self.endpoints.purge(TEST_ENTITY_ID)
        self.assertEqual(mock_request.call_args[1]["url"], f"{self.base_url}/{TEST_ENTITY_ID}/purge")

    @mock.patch("requests.sessions.Session.request")
    def test_terminate_posts_to_terminate_route(self, mock_request):
        self.respond(mock_request, {})
        self.endpoints.terminate(TEST_ENTITY_ID)
        self.assertEqual(mock_request.call_args[1]["url"], f"{self.base_url}/{TEST_ENTITY_ID}/terminate")

    @mock.patch("requests.sessions.Session.request")
    def test_estimate_charge_posts_the_config_to_estimate_route(self, mock_request):
        self.respond(mock_request, {"estimate": {"label": "Estimate"}})
        config = {"name": "job", "compute": JOB["compute"]}
        self.assertEqual(self.endpoints.estimate_charge(config), {"estimate": {"label": "Estimate"}})
        self.assertEqual(mock_request.call_args[1]["url"], f"{self.base_url}/estimate")
        self.assertEqual(json.loads(mock_request.call_args[1]["data"]), config)

    def test_build_config_leaves_out_the_owner_when_none_is_given(self):
        config = self.endpoints.build_config(["material"], "workflow", "project", None, "job")

        self.assertNotIn("owner", config)

    @mock.patch("requests.sessions.Session.request")
    def test_get_summary(self, mock_request):
        for job in (JOB, MULTI_MATERIAL_JOB):
            self.respond(mock_request, job, {"name": "Benzene"})
            summary = self.endpoints.get_summary(TEST_ENTITY_ID)
            self.assertEqual(summary, "Benzene · NWChem Frequency · cluster-001 D · 1 × 2 cores · 01:00:00")
            self.assertTrue(mock_request.call_args[1]["url"].endswith("/materials/materialId"))

    @mock.patch("requests.sessions.Session.request")
    def test_get_page_url(self, mock_request):
        self.respond(mock_request, JOB)
        page_url = f"https://{self.host}:{self.port}/seminar/projects/seminar-default/jobs/{TEST_ENTITY_ID}"
        self.assertEqual(self.endpoints.get_page_url(TEST_ENTITY_ID), page_url)

    @mock.patch("requests.sessions.Session.request")
    def test_read_file_returns_the_whole_file_at_the_path(self, mock_request):
        files_response = self.mock_response(json.dumps({"status": "success", "data": FILES}))
        content = "\n".join(str(line) for line in range(1000))
        mock_request.side_effect = [files_response, self.mock_response(content)]
        self.assertEqual(self.endpoints.read_file(TEST_ENTITY_ID, "pw_scf.out"), content)

    @mock.patch("requests.sessions.Session.request")
    def test_read_file_returns_the_last_lines_when_tail_lines_is_given(self, mock_request):
        files_response = self.mock_response(json.dumps({"status": "success", "data": FILES}))
        mock_request.side_effect = [files_response, self.mock_response("1\n2\n3")]
        self.assertEqual(self.endpoints.read_file(TEST_ENTITY_ID, "pw_scf.out", tail_lines=2), "2\n3")
        self.assertEqual(mock_request.call_args[1]["url"], "https://f/out")

    @mock.patch("requests.sessions.Session.request")
    def test_read_file_names_the_files_when_the_path_is_not_there(self, mock_request):
        self.respond(mock_request, FILES)
        with self.assertRaisesRegex(ValueError, "No file nwchem.out in job .*; files: pw_scf.out.1, pw_scf.out"):
            self.endpoints.read_file(TEST_ENTITY_ID, "nwchem.out")
