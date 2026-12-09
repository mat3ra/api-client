import inspect
from unittest import mock

import pytest
from mat3ra.api_client.mcp import OPERATIONS, get_tools

CALL = {"tool": "jobs_update", "endpoint": "jobs", "method": "update", "arguments": {"id_": "job", "modifier": {}}}


@pytest.mark.parametrize(("operation", "tool"), zip(OPERATIONS, get_tools(mock.Mock)))
def test_get_tools(operation, tool):
    endpoint, method = operation
    assert tool.__name__ == f"{endpoint}_{method.__name__}"
    assert list(inspect.signature(tool).parameters.values()) == list(inspect.signature(method).parameters.values())[1:]
    assert tool.__doc__ == method.__doc__
    assert all(
        parameter.annotation is not inspect.Parameter.empty and not parameter.name.startswith("_")
        for parameter in inspect.signature(tool).parameters.values()
    )


def test_tool_calls_the_client_method():
    client = mock.Mock()
    tool = next(tool for tool in get_tools(lambda: client) if tool.__name__ == CALL["tool"])

    result = tool(**CALL["arguments"])

    method = getattr(getattr(client, CALL["endpoint"]), CALL["method"])
    method.assert_called_once_with(**CALL["arguments"])
    assert result == method.return_value
