import json
from typing import Optional

from . import BaseEndpoint
from .enums import DEFAULT_API_VERSION, SECURE


class EntityEndpoint(BaseEndpoint):
    """
    Exabyte Entity endpoint.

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
        headers (dict): default HTTP headers.
        page_path (str): path of an entity's page on the platform, filled from the entity and the endpoint name.
    """

    page_path = "/{entity[owner][slug]}/{name}/{entity[_id]}"

    def __init__(self, host, port, account_id, auth_token, version=DEFAULT_API_VERSION, secure=SECURE, **kwargs):
        super(EntityEndpoint, self).__init__(host, port, version, secure, **kwargs)
        self.name = None
        self.headers = self.get_headers(account_id, auth_token)

    def list(self, query: Optional[dict] = None, projection: Optional[dict] = None):
        """
        Returns a list of entities.

        Args:
            query (dict): Mongo query. Defaults to {}.
            projection (dict): {"fields": {...}, "limit": n, "skip": n, "sort": {...}}. Defaults to {}.
                "fields" takes all 1 (include) or all 0 (exclude); only `_id: 0` mixes. With "fields", a
                material's `basis.constraints` and `metadata.boundaryConditions` are not added.

        Returns:
            list[dict]
        """
        params = {"query": json.dumps(query or {}), "projection": json.dumps(projection or {})}
        return self.request("GET", self.name, params=params, headers=self.headers)

    def get(self, id_: str):
        """
        Returns a entity with given ID.

        Args:
            id_ (str): entity ID.

        Returns:
             dict: entity.
        """
        return self.request("GET", "/".join((self.name, id_)), headers=self.headers)

    def get_page_url(self, id_: str):
        """
        Returns the address of the entity's page on the platform, to give the user.

        Args:
            id_ (str): entity ID.

        Returns:
            str: page URL.
        """
        return self.base_url + self.page_path.format(entity=self.get(id_), name=self.name)

    def delete(self, id_: str):
        """
        Deletes a given entity.

        Args:
            id_ (str): entity ID.
        """
        return self.request("DELETE", "/".join((self.name, id_)), headers=self.headers)

    def update(self, id_: str, modifier: dict, parameters: Optional[dict] = None):
        """
        Updates a entity with given ID.

        Args:
            id_ (str): entity ID.
            modifier (dict): a dictionary of key-values to update entity with.
            parameters (dict): additional request parameters.

        Returns:
             dict: updated entity.
        """
        return self.request("PATCH", "/".join((self.name, id_)), data=json.dumps(modifier), headers=self.headers,
                            params=parameters)

    def create(self, config: dict, owner_id: Optional[str] = None):
        """
        Creates a new entity.

        Args:
            config (dict): entity config.
            owner_id (str): owner ID. Entity is created under user's default account if not specified.

        Returns:
             dict: new entity.
        """
        if owner_id:
            config["owner"] = {"_id": owner_id}
        return self.request("PUT", "/".join((self.name, "create")), data=json.dumps(config), headers=self.headers)

    def copy(self, id_: str):
        """
        Copies a entity with given ID.

        Args:
            id_ (str): entity ID.

        Returns:
             dict: new entity.
        """
        return self.request("POST", "/".join((self.name, id_, "copy")), headers=self.headers)
