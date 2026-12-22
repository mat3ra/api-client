import inspect
import re
from unittest import mock

import pytest
from mat3ra.api_client import APIClient, AuthContext
from mat3ra.api_client.mcp import CREATE, DELETE, OPERATIONS, READ, UPDATE, get_tools

CLIENT = APIClient(
    host="localhost", port=3000, version="2018-10-01", secure=False, auth=AuthContext(access_token="token")
)

# The HTTP methods an operation of each type may use. POST is the platform's verb for actions: copies and imports
# create, moves, submits and terminations update.
HTTP_METHODS_BY_OPERATION_TYPE = {
    CREATE: {"PUT", "POST"},
    READ: {"GET"},
    UPDATE: {"PATCH", "POST"},
    DELETE: {"DELETE"},
}
HTTP_METHOD_PATTERN = re.compile(r'"(GET|PUT|PATCH|POST|DELETE)"')
TITLES = [title for _, _, title, _ in OPERATIONS]

JOBS_UPDATE_CALL = {
    "tool": "jobs_update",
    "endpoint": "jobs",
    "method": "update",
    "arguments": {"id_": "job", "modifier": {}},
}


@pytest.mark.parametrize(("operation", "tool"), zip(OPERATIONS, get_tools(mock.Mock)))
def test_get_tools(operation, tool):
    endpoint, method, title, operation_type = operation
    assert getattr(type(getattr(CLIENT, endpoint)), method.__name__) is method
    assert tool.__name__ == f"{endpoint}_{method.__name__}"
    assert list(inspect.signature(tool).parameters.values()) == list(inspect.signature(method).parameters.values())[1:]
    assert tool.__doc__ == method.__doc__
    assert tool.title == title
    assert tool.operation_type == operation_type
    assert all(
        parameter.annotation is not inspect.Parameter.empty and not parameter.name.startswith("_")
        for parameter in inspect.signature(tool).parameters.values()
    )


def test_tool_calls_the_client_method():
    client = mock.Mock()
    tool = next(tool for tool in get_tools(lambda: client) if tool.__name__ == JOBS_UPDATE_CALL["tool"])

    result = tool(**JOBS_UPDATE_CALL["arguments"])

    method = getattr(getattr(client, JOBS_UPDATE_CALL["endpoint"]), JOBS_UPDATE_CALL["method"])
    method.assert_called_once_with(**JOBS_UPDATE_CALL["arguments"])
    assert result == method.return_value


@pytest.mark.parametrize("operation", OPERATIONS)
def test_operation_type_fits_the_http_methods(operation):
    _, method, _, operation_type = operation
    http_methods = set(HTTP_METHOD_PATTERN.findall(inspect.getsource(method)))

    # A method that names no HTTP method calls others that do, and passes with the empty set.
    assert http_methods <= HTTP_METHODS_BY_OPERATION_TYPE[operation_type]


def test_titles_are_distinct():
    assert len(set(TITLES)) == len(TITLES)
