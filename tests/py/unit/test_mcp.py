import inspect
from unittest import mock

import pytest
from mat3ra.api_client import APIClient, AuthContext
from mat3ra.api_client.mcp import OPERATIONS, get_tools

CLIENT = APIClient(
    host="localhost", port=3000, version="2018-10-01", secure=False, auth=AuthContext(access_token="token")
)

JOBS_UPDATE_CALL = {
    "tool": "jobs_update",
    "endpoint": "jobs",
    "method": "update",
    "arguments": {"id_": "job", "modifier": {}},
}


@pytest.mark.parametrize(("operation", "tool"), zip(OPERATIONS, get_tools(mock.Mock)))
def test_get_tools(operation, tool):
    endpoint, method = operation
    assert getattr(type(getattr(CLIENT, endpoint)), method.__name__) is method
    assert tool.__name__ == f"{endpoint}_{method.__name__}"
    assert list(inspect.signature(tool).parameters.values()) == list(inspect.signature(method).parameters.values())[1:]
    assert tool.__doc__ == method.__doc__
    assert all(
        parameter.annotation is not inspect.Parameter.empty and not parameter.name.startswith("_")
        for parameter in inspect.signature(tool).parameters.values()
    )


@pytest.mark.parametrize(("tool_name", "is_read_only"), [("jobs_get", True), ("jobs_submit", False)])
def test_tool_is_read_only(tool_name, is_read_only):
    tool = next(tool for tool in get_tools(mock.Mock) if tool.__name__ == tool_name)

    assert tool.is_read_only is is_read_only


def test_tool_calls_the_client_method():
    client = mock.Mock()
    tool = next(tool for tool in get_tools(lambda: client) if tool.__name__ == JOBS_UPDATE_CALL["tool"])

    result = tool(**JOBS_UPDATE_CALL["arguments"])

    method = getattr(getattr(client, JOBS_UPDATE_CALL["endpoint"]), JOBS_UPDATE_CALL["method"])
    method.assert_called_once_with(**JOBS_UPDATE_CALL["arguments"])
    assert result == method.return_value
