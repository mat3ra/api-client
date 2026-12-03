"""Unit tests for tools.property."""

from unittest.mock import MagicMock

import pytest
from mat3ra.api_client.tools.property import find_total_energy_for_material, get_fermi_energy_properties_for_job

MATERIAL_ID = "material-a"
EXABYTE_ID = "exabyte-a"
MATERIAL = {"_id": MATERIAL_ID, "exabyteId": EXABYTE_ID}
OWNER_ACCOUNT_ID = "account-a"
GROUP = "qe:dft:lda:pz"
PRECISION_VALUE = 1116
TOTAL_ENERGY_PROPERTY = {"data": {"value": -12.34}, "precision": {"value": 0.001}}
JOB_ID = "job-a"
FERMI_ENERGY_FLOWCHART_ID = "pw-scf"
FERMI_ENERGY_PROPERTY = {"name": "fermi_energy", "value": 5.1}
JOB_WITH_FERMI_ENERGY_UNIT = {
    "_id": JOB_ID,
    "workflow": {
        "subworkflows": [{"units": [{"flowchartId": FERMI_ENERGY_FLOWCHART_ID, "results": [{"name": "fermi_energy"}]}]}]
    },
}
JOB_WITHOUT_FERMI_ENERGY_UNIT = {
    "_id": JOB_ID,
    "workflow": {"subworkflows": [{"units": [{"flowchartId": "pw-relax", "results": [{"name": "total_energy"}]}]}]},
}


def _client():
    client = MagicMock()
    client.materials.get.return_value = MATERIAL
    client.properties.list.return_value = [TOTAL_ENERGY_PROPERTY]
    client.my_account.id = OWNER_ACCOUNT_ID
    # entity_cache is often None right after auth -- this must not be relied on.
    client.my_account.entity_cache = None
    return client


def test_find_total_energy_for_material_defaults_to_my_account_scope():
    client = _client()

    result = find_total_energy_for_material(client, MATERIAL_ID)

    client.materials.get.assert_called_once_with(MATERIAL_ID)
    client.properties.list.assert_called_once_with(
        query={
            "exabyteId": EXABYTE_ID,
            "slug": "total_energy",
            "owner._id": OWNER_ACCOUNT_ID,
        },
        projection={"sort": {"precision.value": -1}, "limit": 1},
    )
    client.jobs.list.assert_not_called()
    assert result == TOTAL_ENERGY_PROPERTY


def test_find_total_energy_for_material_my_account_scope():
    client = _client()

    find_total_energy_for_material(client, MATERIAL_ID, source="my_account")

    client.properties.list.assert_called_once_with(
        query={
            "exabyteId": EXABYTE_ID,
            "slug": "total_energy",
            "owner._id": OWNER_ACCOUNT_ID,
        },
        projection={"sort": {"precision.value": -1}, "limit": 1},
    )


def test_find_total_energy_for_material_curators_scope():
    client = _client()

    find_total_energy_for_material(client, MATERIAL_ID, source="curators")

    client.properties.list.assert_called_once_with(
        query={
            "exabyteId": EXABYTE_ID,
            "slug": "total_energy",
            "owner.slug": "curators",
        },
        projection={"sort": {"precision.value": -1}, "limit": 1},
    )


def test_find_total_energy_for_material_public_scope_has_no_owner_filter():
    client = _client()

    find_total_energy_for_material(client, MATERIAL_ID, source="public")

    client.properties.list.assert_called_once_with(
        query={
            "exabyteId": EXABYTE_ID,
            "slug": "total_energy",
        },
        projection={"sort": {"precision.value": -1}, "limit": 1},
    )


def test_find_total_energy_for_material_constrains_group_and_precision():
    client = _client()

    find_total_energy_for_material(client, MATERIAL_ID, group=GROUP, precision_value=PRECISION_VALUE)

    client.properties.list.assert_called_once_with(
        query={
            "exabyteId": EXABYTE_ID,
            "slug": "total_energy",
            "group": GROUP,
            "precision.value": PRECISION_VALUE,
            "owner._id": OWNER_ACCOUNT_ID,
        },
        projection={"sort": {"precision.value": -1}, "limit": 1},
    )


def test_find_total_energy_for_material_rejects_invalid_source():
    client = _client()

    with pytest.raises(ValueError, match="Invalid source"):
        find_total_energy_for_material(client, MATERIAL_ID, source="everyone")


def test_find_total_energy_for_material_returns_none_when_no_property_found():
    client = _client()
    client.properties.list.return_value = []

    result = find_total_energy_for_material(client, MATERIAL_ID)

    assert result is None


def test_find_total_energy_for_material_returns_none_when_material_has_no_exabyte_id():
    client = _client()
    client.materials.get.return_value = {"_id": MATERIAL_ID}

    result = find_total_energy_for_material(client, MATERIAL_ID)

    client.properties.list.assert_not_called()
    assert result is None


def test_get_fermi_energy_properties_for_job_reads_the_unit_that_declares_fermi_energy():
    client = MagicMock()
    client.jobs.get.return_value = JOB_WITH_FERMI_ENERGY_UNIT
    client.properties.get_for_job.return_value = [FERMI_ENERGY_PROPERTY]

    result = get_fermi_energy_properties_for_job(client, JOB_ID)

    client.jobs.get.assert_called_once_with(JOB_ID)
    client.properties.get_for_job.assert_called_once_with(JOB_ID, "fermi_energy", FERMI_ENERGY_FLOWCHART_ID)
    assert result == [FERMI_ENERGY_PROPERTY]


def test_get_fermi_energy_properties_for_job_is_empty_without_a_fermi_energy_unit():
    client = MagicMock()
    client.jobs.get.return_value = JOB_WITHOUT_FERMI_ENERGY_UNIT

    result = get_fermi_energy_properties_for_job(client, JOB_ID)

    client.properties.get_for_job.assert_not_called()
    assert result == []
