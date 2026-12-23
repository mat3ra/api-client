from mat3ra.api_client import APIClient, BankWorkflowEndpoints
from mat3ra.wode import Workflow


def copy_bank_workflow_by_system_name(endpoint: BankWorkflowEndpoints, system_name: str, owner_id: str) -> str:
    """
    Copies a bank workflow with given system name into the account's workflows.

    Args:
        endpoint (BankWorkflowEndpoints): an instance of BankWorkflowEndpoints class
        system_name (str): workflow system name.
        owner_id (str): ID of account to copy the bank workflow into.

    Returns:
        str: ID of the new account workflow

    Raises:
        IndexError: If the bank has no workflow with that system name.
        requests.HTTPError, APIError: If the platform answers with an error.
    """
    bank_workflow_id = endpoint.list({"systemName": system_name})[0]["_id"]
    return endpoint.copy(bank_workflow_id, owner_id)["_id"]


def get_or_create_workflow(api_client: APIClient, workflow: Workflow, owner_id: str) -> Workflow:
    """
    Creates a workflow in the collection if none with the same hash exists under the given owner.
    The saved workflow has no unit contexts (k-grid, cutoffs), so the given workflow is returned with its `_id`.

    Args:
        api_client (APIClient): API client instance carrying the authorization context.
        workflow: mat3ra-wode Workflow object.
        owner_id (str): Account ID under which to search and create.

    Returns:
        Workflow: The given workflow, with the `_id` of the saved one (existing or newly created).

    Raises:
        requests.HTTPError, APIError: If the platform answers with an error.
    """
    existing = api_client.workflows.list({"hash": workflow.hash, "owner._id": owner_id})
    if existing:
        print(f"♻️  Reusing already existing Workflow: {existing[0]['_id']}")
        workflow.id = existing[0]["_id"]
        return workflow
    created = api_client.workflows.create(workflow.to_dict_without_special_keys(), owner_id=owner_id)
    print(f"✅ Workflow created: {created['_id']}")
    workflow.id = created["_id"]
    return workflow
