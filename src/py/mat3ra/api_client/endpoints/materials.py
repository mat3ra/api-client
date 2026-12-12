import json
from typing import Optional
from .entity import EntityEndpoint
from .enums import DEFAULT_API_VERSION, SECURE
from ..utils.http import BaseConnection
from .mixins.default import DefaultableEntityEndpointsMixin
from .mixins.page import EntityPageEndpointsMixin
from .mixins.set import EntitySetEndpointsMixin
from ..utils.materials import get_materialsproject_url


class MaterialEndpoints(
    EntitySetEndpointsMixin, DefaultableEntityEndpointsMixin, EntityPageEndpointsMixin, EntityEndpoint
):
    """
    Material endpoints.

    Args:
        host (str): API hostname.
        port (int): API port number.
        account_id (str): account ID.
        auth_token (str): authentication token.
        version (str): API version.
        secure (bool): whether to use secure http protocol (https vs http).
        kwargs (dict): a dictionary of HTTP session options.
            timeout (int): session timeout in seconds.

    Attributes:
        name (str): endpoint name.
    """

    def __init__(self, host, port, account_id, auth_token, version=DEFAULT_API_VERSION, secure=SECURE, **kwargs):
        super(MaterialEndpoints, self).__init__(host, port, account_id, auth_token, version, secure, **kwargs)
        self.name = "materials"

    def create(self, config: dict, owner_id: Optional[str] = None):
        """
        Creates a new material.

        Take the material from the account or the Bank first (`materials_list`, `bank_materials_list`,
        `bank_materials_copy`) and keep its `external` {source, id, url}: it says where the structure comes from.
        A structure built in code has no source: end its name with "(built)" and tell the user it was built.
        A structure in a file format is saved with `materials_import_from_file`.

        Args:
            config (dict): material: `name`, `basis`, `lattice`, `external`, and `isNonPeriodic` true for a molecule.
            owner_id (str): owner ID. Material is created under user's default account if not specified.

        Returns:
             dict: new material.
        """
        return super(MaterialEndpoints, self).create(config, owner_id)

    def import_from_file(
        self, name: str, content: str, owner_id: Optional[str] = None, format: str = "poscar", tags: tuple = ()
    ):
        """
        Imports a material from the given file.

        Args:
            name (str): material name.
            content (str): material as string.
            format (str): material format: "poscar", "cif", "espresso-in", or "json" for a made Material, which keeps
                its `isNonPeriodic`.
            owner_id (str): owner ID. Material is created under user's default account by default.
            tags (tuple[str]) a list of tags that should be assigned to the material. For a molecule in POSCAR or CIF,
                pass ["non-periodic"]: it sets `isNonPeriodic`.

        Returns:
            dict
        """
        data = {"name": name, "content": content, "format": format, "owner._id": owner_id, "tags": tags}
        return self.request("POST", "/".join((self.name, "import")), headers=self.headers, data=json.dumps(data))

    def import_from_materialsproject(self, api_key, material_ids, owner_id=None, tags=[]):
        """
        Imports a given material from materialsproject

        Args:
            api_key (str): materialsproject API key.
            material_ids (list): a list of materialsproject IDs.
            owner_id (str): material owner Id.
            tags (list): material tags,

        Returns:
            list[dict]: list of imported materials
        """
        materials = []
        conn = BaseConnection()
        with conn:
            for material_id in material_ids:
                conn.request("GET", get_materialsproject_url(material_id), params={"API_KEY": api_key})
                material = conn.json()["response"][0]
                tags.extend(material.get("tags", []))
                materials.append(self.import_from_file(material["material_id"], material["cif"], owner_id, "cif", tags))
        return materials
