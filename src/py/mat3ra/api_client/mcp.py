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

OPERATIONS = [
    ("materials", MaterialEndpoints.list),
    ("materials", MaterialEndpoints.get),
    ("materials", MaterialEndpoints.get_page_url),
    ("materials", MaterialEndpoints.create),
    ("materials", MaterialEndpoints.update),
    ("materials", MaterialEndpoints.delete),
    ("materials", MaterialEndpoints.copy),
    ("materials", MaterialEndpoints.import_from_file),
    ("materials", MaterialEndpoints.create_set),
    ("materials", MaterialEndpoints.move_to_set),
    ("bank_materials", BankMaterialEndpoints.list),
    ("bank_materials", BankMaterialEndpoints.copy),
    ("bank_workflows", BankWorkflowEndpoints.list),
    ("bank_workflows", BankWorkflowEndpoints.copy),
    ("workflows", WorkflowEndpoints.list),
    ("workflows", WorkflowEndpoints.get),
    ("workflows", WorkflowEndpoints.get_page_url),
    ("workflows", WorkflowEndpoints.create),
    ("workflows", WorkflowEndpoints.update),
    ("workflows", WorkflowEndpoints.copy),
    ("jobs", JobEndpoints.build_compute_config),
    ("jobs", JobEndpoints.create_by_ids),
    ("jobs", JobEndpoints.get),
    ("jobs", JobEndpoints.get_page_url),
    ("jobs", JobEndpoints.get_summary),
    ("jobs", JobEndpoints.update),
    ("jobs", JobEndpoints.submit),
    ("jobs", JobEndpoints.terminate),
    ("jobs", JobEndpoints.list_files),
    ("jobs", JobEndpoints.read_file),
    ("jobs", JobEndpoints.create_set),
    ("jobs", JobEndpoints.move_to_set),
    ("properties", PropertiesEndpoints.list_for_job),
    ("properties", PropertiesEndpoints.get_for_job),
    ("charges", ChargeEndpoints.get_by_job),
    ("projects", ProjectEndpoints.list),
    ("clusters", ClustersEndpoint.list),
]
INSTRUCTIONS = (
    "To run a calculation, follow its workflow notebook: find it with search_examples, read it with read_examples "
    "(for example made/workflows/band_gap.md) and run that code as a script. A workflow is named by the calculation, "
    "never by the material. The tools find materials and workflows, show the job's page (jobs_get_page_url), submit "
    "(jobs_submit), report status (jobs_get) and read the result (properties_get_for_job). "
    "An agent that cannot run Python copies the material and the workflow with bank_materials_copy and "
    "bank_workflows_copy and creates the job with jobs_create_by_ids and the compute of jobs_build_compute_config. "
    "Take a material from the account or the Bank first and keep its `external`: it says where the structure comes "
    'from. A structure built in code ends its name with "(built)" and you tell the user it was built; a molecule has '
    "`isNonPeriodic` true; a structure in a file format is saved with materials_import_from_file."
)


def call_client_method(get_client: Callable[[], APIClient], endpoint: str, method_name: str, /, **kwargs):
    """
    Calls the method on the client that `get_client` returns when the tool runs, so tools exist before any client does.
    """
    return getattr(getattr(get_client(), endpoint), method_name)(**kwargs)


def build_tool(get_client: Callable[[], APIClient], endpoint: str, method: Callable) -> Callable:
    """
    Returns a function named `<endpoint>_<method>` with the method's signature (without `self`) and docstring.
    """
    tool = functools.partial(call_client_method, get_client, endpoint, method.__name__)
    tool.__signature__ = inspect.Signature(list(inspect.signature(method).parameters.values())[1:])
    tool.__name__ = f"{endpoint}_{method.__name__}"
    tool.__doc__ = method.__doc__
    return tool


def get_tools(get_client: Callable[[], APIClient]) -> List[Callable]:
    """
    Returns one tool per operation in OPERATIONS. Every parameter of a listed method must be annotated,
    and none may have a name starting with `_`.
    """
    return [build_tool(get_client, endpoint, method) for endpoint, method in OPERATIONS]
