from unittest.mock import MagicMock

import pytest
from mat3ra.api_client.tools.workflow import get_or_create_workflow
from mat3ra.made.material import Material
from mat3ra.standata.workflows import WorkflowStandata
from mat3ra.wode.tools.workflow import apply_kgrid_to_unit_context_by_name
from mat3ra.wode.workflows import Workflow

OWNER_ID = "account-1"
KGRID = [12, 12, 1]
SAVED_WORKFLOW = {**WorkflowStandata.get_by_name_first_match("total_energy"), "_id": "workflow-1"}


@pytest.mark.parametrize(("existing", "created"), [([SAVED_WORKFLOW], None), ([], SAVED_WORKFLOW)])
def test_get_or_create_workflow_returns_the_given_workflow_with_the_saved_id(existing, created):
    client = MagicMock()
    client.workflows.list.return_value = existing
    client.workflows.create.return_value = created
    workflow = Workflow.create({**SAVED_WORKFLOW, "_id": "unsaved"})
    apply_kgrid_to_unit_context_by_name(workflow, KGRID, "pw_scf", material=Material.create_default())

    workflow = get_or_create_workflow(client, workflow, OWNER_ID)

    assert isinstance(workflow, Workflow)
    assert workflow.id == SAVED_WORKFLOW["_id"]
    assert workflow.subworkflows[0].units[0].context[0]["data"]["dimensions"] == KGRID
