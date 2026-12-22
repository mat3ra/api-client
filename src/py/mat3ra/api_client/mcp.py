import functools
import inspect
from typing import Callable, List

from .client import APIClient
from .endpoints.bank_materials import BankMaterialEndpoints
from .endpoints.bank_workflows import BankWorkflowEndpoints
from .endpoints.charges import ChargeEndpoints
from .endpoints.clusters import ClustersEndpoint
from .endpoints.jobs import JobEndpoints
from .endpoints.materials import MaterialEndpoints
from .endpoints.projects import ProjectEndpoints
from .endpoints.properties import PropertiesEndpoints
from .endpoints.workflows import WorkflowEndpoints

# Methods that send only GET requests, or none.
READING_OPERATIONS = [
    ("materials", MaterialEndpoints.list),
    ("materials", MaterialEndpoints.get),
    ("materials", MaterialEndpoints.get_page_url),
    ("bank_materials", BankMaterialEndpoints.list),
    ("bank_workflows", BankWorkflowEndpoints.list),
    ("workflows", WorkflowEndpoints.list),
    ("workflows", WorkflowEndpoints.get),
    ("workflows", WorkflowEndpoints.get_page_url),
    ("jobs", JobEndpoints.build_compute_config),
    ("jobs", JobEndpoints.get),
    ("jobs", JobEndpoints.get_page_url),
    ("jobs", JobEndpoints.get_summary),
    ("jobs", JobEndpoints.list_files),
    ("jobs", JobEndpoints.read_file),
    ("properties", PropertiesEndpoints.list_for_job),
    ("properties", PropertiesEndpoints.get_for_job),
    ("charges", ChargeEndpoints.get_by_job),
    ("projects", ProjectEndpoints.list),
    ("clusters", ClustersEndpoint.list),
]

# Methods that send a POST, PUT, PATCH or DELETE request.
WRITING_OPERATIONS = [
    ("materials", MaterialEndpoints.create),
    ("materials", MaterialEndpoints.update),
    ("materials", MaterialEndpoints.delete),
    ("materials", MaterialEndpoints.copy),
    ("materials", MaterialEndpoints.import_from_file),
    ("materials", MaterialEndpoints.create_set),
    ("materials", MaterialEndpoints.move_to_set),
    ("bank_materials", BankMaterialEndpoints.copy),
    ("bank_workflows", BankWorkflowEndpoints.copy),
    ("workflows", WorkflowEndpoints.create),
    ("workflows", WorkflowEndpoints.update),
    ("workflows", WorkflowEndpoints.copy),
    ("jobs", JobEndpoints.create_by_ids),
    ("jobs", JobEndpoints.update),
    ("jobs", JobEndpoints.submit),
    ("jobs", JobEndpoints.terminate),
    ("jobs", JobEndpoints.create_set),
    ("jobs", JobEndpoints.move_to_set),
]

OPERATIONS = READING_OPERATIONS + WRITING_OPERATIONS


def call_client_method(get_client: Callable[[], APIClient], endpoint: str, method_name: str, /, **kwargs):
    """
    Calls the method on the client that `get_client` returns when the tool runs, so tools exist before any client does.
    """
    return getattr(getattr(get_client(), endpoint), method_name)(**kwargs)


def build_tool(get_client: Callable[[], APIClient], endpoint: str, method: Callable, is_read_only: bool) -> Callable:
    """
    Returns a function named `<endpoint>_<method>` with the method's signature (without `self`) and docstring,
    and `is_read_only`: whether the method sends only GET requests, or none.
    """
    tool = functools.partial(call_client_method, get_client, endpoint, method.__name__)
    tool.__signature__ = inspect.Signature(list(inspect.signature(method).parameters.values())[1:])
    tool.__name__ = f"{endpoint}_{method.__name__}"
    tool.__doc__ = method.__doc__
    tool.is_read_only = is_read_only
    return tool


def get_tools(get_client: Callable[[], APIClient]) -> List[Callable]:
    """
    Returns one tool per operation in OPERATIONS, with `is_read_only` set for READING_OPERATIONS.
    Every parameter of a listed method must be annotated, and none may have a name starting with `_`.
    """
    return [
        build_tool(get_client, endpoint, method, (endpoint, method) in READING_OPERATIONS)
        for endpoint, method in OPERATIONS
    ]
