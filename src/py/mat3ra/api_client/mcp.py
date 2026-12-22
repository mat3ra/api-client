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

# What an operation does, in CRUD terms. An MCP server tells its clients, which ask the user before a tool that does more
# than read. An operation that is none of the four takes the closest: submitting or terminating a job updates it.
CREATE = "create"
READ = "read"
UPDATE = "update"
DELETE = "delete"

# One tool per operation: the endpoint of the client, its method, the title a client shows to a person, and the type.
OPERATIONS = [
    ("materials", MaterialEndpoints.list, "List materials", READ),
    ("materials", MaterialEndpoints.get, "Get a material", READ),
    ("materials", MaterialEndpoints.get_page_url, "Get the page URL of a material", READ),
    ("materials", MaterialEndpoints.create, "Create a material", CREATE),
    ("materials", MaterialEndpoints.update, "Update a material", UPDATE),
    ("materials", MaterialEndpoints.delete, "Delete a material", DELETE),
    ("materials", MaterialEndpoints.copy, "Copy a material", CREATE),
    ("materials", MaterialEndpoints.import_from_file, "Import a material from a file", CREATE),
    ("materials", MaterialEndpoints.create_set, "Create a set of materials", CREATE),
    ("materials", MaterialEndpoints.move_to_set, "Move a material to a set", UPDATE),
    ("bank_materials", BankMaterialEndpoints.list, "List bank materials", READ),
    ("bank_materials", BankMaterialEndpoints.copy, "Copy a bank material to the account", CREATE),
    ("bank_workflows", BankWorkflowEndpoints.list, "List bank workflows", READ),
    ("bank_workflows", BankWorkflowEndpoints.copy, "Copy a bank workflow to the account", CREATE),
    ("workflows", WorkflowEndpoints.list, "List workflows", READ),
    ("workflows", WorkflowEndpoints.get, "Get a workflow", READ),
    ("workflows", WorkflowEndpoints.get_page_url, "Get the page URL of a workflow", READ),
    ("workflows", WorkflowEndpoints.create, "Create a workflow", CREATE),
    ("workflows", WorkflowEndpoints.update, "Update a workflow", UPDATE),
    ("workflows", WorkflowEndpoints.copy, "Copy a workflow", CREATE),
    ("jobs", JobEndpoints.build_compute_config, "Build the compute configuration of a job", READ),
    ("jobs", JobEndpoints.create_by_ids, "Create jobs", CREATE),
    ("jobs", JobEndpoints.get, "Get a job", READ),
    ("jobs", JobEndpoints.get_page_url, "Get the page URL of a job", READ),
    ("jobs", JobEndpoints.get_summary, "Get the summary of a job", READ),
    ("jobs", JobEndpoints.update, "Update a job", UPDATE),
    ("jobs", JobEndpoints.submit, "Submit a job", UPDATE),
    ("jobs", JobEndpoints.terminate, "Terminate a job", UPDATE),
    ("jobs", JobEndpoints.list_files, "List the files of a job", READ),
    ("jobs", JobEndpoints.read_file, "Read a file of a job", READ),
    ("jobs", JobEndpoints.create_set, "Create a set of jobs", CREATE),
    ("jobs", JobEndpoints.move_to_set, "Move a job to a set", UPDATE),
    ("properties", PropertiesEndpoints.list_for_job, "List the properties of a job", READ),
    ("properties", PropertiesEndpoints.get_for_job, "Get a property of a job", READ),
    ("charges", ChargeEndpoints.get_by_job, "Get the charge of a job", READ),
    ("projects", ProjectEndpoints.list, "List projects", READ),
    ("clusters", ClustersEndpoint.list, "List clusters", READ),
]


def call_client_method(get_client: Callable[[], APIClient], endpoint: str, method_name: str, /, **kwargs):
    """
    Calls the method on the client that `get_client` returns when the tool runs, so tools exist before any client does.
    """
    return getattr(getattr(get_client(), endpoint), method_name)(**kwargs)


def build_tool(
    get_client: Callable[[], APIClient], endpoint: str, method: Callable, title: str, operation_type: str
) -> Callable:
    """
    Returns a function named `<endpoint>_<method>` with the method's signature (without `self`) and docstring. It
    carries the `title` to show a person and the `operation_type` (CREATE, READ, UPDATE or DELETE).
    """
    tool = functools.partial(call_client_method, get_client, endpoint, method.__name__)
    tool.__signature__ = inspect.Signature(list(inspect.signature(method).parameters.values())[1:])
    tool.__name__ = f"{endpoint}_{method.__name__}"
    tool.__doc__ = method.__doc__
    tool.title = title
    tool.operation_type = operation_type
    return tool


def get_tools(get_client: Callable[[], APIClient]) -> List[Callable]:
    """
    Returns one tool per operation in OPERATIONS. Every parameter of a listed method must be annotated,
    and none may have a name starting with `_`.
    """
    return [build_tool(get_client, *operation) for operation in OPERATIONS]
