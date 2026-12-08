from typing import List, Optional

from mat3ra.api_client import APIClient, PropertiesEndpoints
from mat3ra.prode import PropertyName
from mat3ra.wode.tools.job import job_get_fermi_energy_flowchart_id


def find_total_energy_for_material(
    api_client: APIClient,
    material_id: str,
    source: str = "my_account",
    group: Optional[str] = None,
    precision_value: Optional[float] = None,
) -> Optional[dict]:
    """
    Find the best-precision total_energy property for a material. Mirrors the
    platform's "Resolve Total Energies for Elemental Materials" subworkflow,
    which queries properties directly by material and selects by precision --
    no job lookup involved.

    Properties are keyed by the material's `exabyteId`, not its platform `_id`,
    so the material is fetched first to resolve that field.

    Args:
        api_client (APIClient): API client instance.
        material_id (str): Material _id to look up the total_energy property for.
        source (str): Source of the total energy property: `my_account` (default), `curators` or
            `public`.
        group (str, optional): Model identifier the property must carry, e.g. `qe:dft:lda:pz`.
            Without it a property computed with a different model is returned.
        precision_value (float, optional): `precision.value` (KPPRA) the property must carry.

    Returns:
        dict, optional: The best-precision total_energy property, or None if none exists. Its `data.value` is in
            the unit named by `data.units`.

    Raises:
        ValueError: If `source` is not `public`, `curators` or `my_account`.
        requests.HTTPError, APIError: If the platform answers with an error.
    """
    material = api_client.materials.get(material_id)
    exabyte_id = material.get("exabyteId")
    if not exabyte_id:
        return None
    query = {"exabyteId": exabyte_id, "slug": "total_energy"}
    if group:
        query["group"] = group
    if precision_value is not None:
        query["precision.value"] = precision_value
    if source == "curators":
        query["owner.slug"] = "curators"
    elif source == "my_account":
        query["owner._id"] = api_client.my_account.id
    elif source != "public":
        raise ValueError(f"Invalid source: {source!r}. Expected 'public', 'curators', or 'my_account'.")
    properties = api_client.properties.list(
        query=query,
        projection={"sort": {"precision.value": -1}, "limit": 1},
    )
    return properties[0] if properties else None


def get_property_by_subworkflow_and_unit_indices(
    endpoint: PropertiesEndpoints, property_name: str, job: dict, subworkflow_index: int, unit_index: int
) -> dict:
    """
    Returns the property extracted in the given unit of the job's subworkflow.

    Args:
        endpoint (PropertiesEndpoints): an instance of PropertiesEndpoints class.
        property_name (str): name of property to extract.
        job (dict): job config to extract the property from.
        subworkflow_index (int): index of subworkflow to extract the property from.
        unit_index (int): index of unit to extract the property from.

    Returns:
        dict: extracted property

    Raises:
        IndexError: If the job has no such subworkflow or unit, or the unit reported no such property.
        requests.HTTPError, APIError: If the platform answers with an error.
    """
    unit_flowchart_id = job["workflow"]["subworkflows"][subworkflow_index]["units"][unit_index]["flowchartId"]
    return endpoint.get_property(job["_id"], unit_flowchart_id, property_name)


def get_properties_for_job(api_client: APIClient, job_id: str, property_name: Optional[str] = None) -> List[dict]:
    """
    Fetch properties for a job.

    Args:
        api_client (APIClient): API client instance carrying the authorization context.
        job_id (str): Job ID.
        property_name (str, optional): Property name, e.g. "total_energy"; all of the job's properties when None.

    Returns:
        list[dict]: Property data, one dict per property; a scalar property's `value` is in the unit named by
            its `units`.

    Raises:
        requests.HTTPError, APIError: If the platform answers with an error.
    """
    return api_client.properties.get_for_job(job_id, property_name)


def get_fermi_energy_properties_for_job(api_client: APIClient, job_id: str) -> List[dict]:
    """
    Fetch the job's Fermi energy property: the one reported by the last unit that declares `fermi_energy`.

    Args:
        api_client (APIClient): API client instance.
        job_id (str): Job ID.

    Returns:
        list[dict]: Fermi energy property data, each `value` in the unit named by its `units`; empty when no
            unit of the job declares it.

    Raises:
        requests.HTTPError, APIError: If the platform answers with an error.
    """
    unit_flowchart_id = job_get_fermi_energy_flowchart_id(api_client.jobs.get(job_id))
    if not unit_flowchart_id:
        return []
    return api_client.properties.get_for_job(job_id, PropertyName.scalar.fermi_energy.value, unit_flowchart_id)
