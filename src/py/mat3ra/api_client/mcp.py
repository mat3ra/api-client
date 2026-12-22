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

# What a tool does to the account, which decides whether an MCP client asks the user before running it.
READS = "reads"  # changes nothing
ADDS = "adds"  # creates something new; nothing existing is changed or lost
CHANGES = "changes"  # changes, moves or deletes something existing, or starts or stops a run

# One tool per operation: the endpoint of the client, its method, the title a client shows to a person, and the effect.
OPERATIONS = [
    ("materials", MaterialEndpoints.list, "List materials", READS),
    ("materials", MaterialEndpoints.get, "Get a material", READS),
    ("materials", MaterialEndpoints.get_page_url, "Get the page URL of a material", READS),
    ("materials", MaterialEndpoints.create, "Create a material", ADDS),
    ("materials", MaterialEndpoints.update, "Update a material", CHANGES),
    ("materials", MaterialEndpoints.delete, "Delete a material", CHANGES),
    ("materials", MaterialEndpoints.copy, "Copy a material", ADDS),
    ("materials", MaterialEndpoints.import_from_file, "Import a material from a file", ADDS),
    ("materials", MaterialEndpoints.create_set, "Create a set of materials", ADDS),
    ("materials", MaterialEndpoints.move_to_set, "Move a material to a set", CHANGES),
    ("bank_materials", BankMaterialEndpoints.list, "List bank materials", READS),
    ("bank_materials", BankMaterialEndpoints.copy, "Copy a bank material to the account", ADDS),
    ("bank_workflows", BankWorkflowEndpoints.list, "List bank workflows", READS),
    ("bank_workflows", BankWorkflowEndpoints.copy, "Copy a bank workflow to the account", ADDS),
    ("workflows", WorkflowEndpoints.list, "List workflows", READS),
    ("workflows", WorkflowEndpoints.get, "Get a workflow", READS),
    ("workflows", WorkflowEndpoints.get_page_url, "Get the page URL of a workflow", READS),
    ("workflows", WorkflowEndpoints.create, "Create a workflow", ADDS),
    ("workflows", WorkflowEndpoints.update, "Update a workflow", CHANGES),
    ("workflows", WorkflowEndpoints.copy, "Copy a workflow", ADDS),
    ("jobs", JobEndpoints.build_compute_config, "Build the compute configuration of a job", READS),
    ("jobs", JobEndpoints.create_by_ids, "Create jobs", ADDS),
    ("jobs", JobEndpoints.get, "Get a job", READS),
    ("jobs", JobEndpoints.get_page_url, "Get the page URL of a job", READS),
    ("jobs", JobEndpoints.get_summary, "Get the summary of a job", READS),
    ("jobs", JobEndpoints.update, "Update a job", CHANGES),
    ("jobs", JobEndpoints.submit, "Submit a job", CHANGES),
    ("jobs", JobEndpoints.terminate, "Terminate a job", CHANGES),
    ("jobs", JobEndpoints.list_files, "List the files of a job", READS),
    ("jobs", JobEndpoints.read_file, "Read a file of a job", READS),
    ("jobs", JobEndpoints.create_set, "Create a set of jobs", ADDS),
    ("jobs", JobEndpoints.move_to_set, "Move a job to a set", CHANGES),
    ("properties", PropertiesEndpoints.list_for_job, "List the properties of a job", READS),
    ("properties", PropertiesEndpoints.get_for_job, "Get a property of a job", READS),
    ("charges", ChargeEndpoints.get_by_job, "Get the charge of a job", READS),
    ("projects", ProjectEndpoints.list, "List projects", READS),
    ("clusters", ClustersEndpoint.list, "List clusters", READS),
]


def call_client_method(get_client: Callable[[], APIClient], endpoint: str, method_name: str, /, **kwargs):
    """
    Calls the method on the client that `get_client` returns when the tool runs, so tools exist before any client does.
    """
    return getattr(getattr(get_client(), endpoint), method_name)(**kwargs)


def build_tool(
    get_client: Callable[[], APIClient], endpoint: str, method: Callable, title: str, effect: str
) -> Callable:
    """
    Returns a function named `<endpoint>_<method>` with the method's signature (without `self`) and docstring. Its
    `title` is the name to show a person; `is_read_only` and `is_destructive` are the hints of an MCP tool.
    """
    tool = functools.partial(call_client_method, get_client, endpoint, method.__name__)
    tool.__signature__ = inspect.Signature(list(inspect.signature(method).parameters.values())[1:])
    tool.__name__ = f"{endpoint}_{method.__name__}"
    tool.__doc__ = method.__doc__
    tool.title = title
    tool.is_read_only = effect == READS
    tool.is_destructive = effect == CHANGES
    return tool


def get_tools(get_client: Callable[[], APIClient]) -> List[Callable]:
    """
    Returns one tool per operation in OPERATIONS. Every parameter of a listed method must be annotated,
    and none may have a name starting with `_`.
    """
    return [build_tool(get_client, *operation) for operation in OPERATIONS]
