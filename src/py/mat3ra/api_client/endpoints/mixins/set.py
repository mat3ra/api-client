import json


class EntitySetEndpointsMixin(object):
    """
    Entity Set endpoints mixin.
    """

    def create_set(self, config: dict):
        """
        Creates a new entity set.

        Args:
            config (dict): entity set config.

        Returns:
             dict: new entity set.
        """
        path_ = "/".join((self.name, "create-set"))
        return self.request("PUT", path_, data=json.dumps(config), headers=self.headers)

    def move_to_set(self, id_: str, old_set_id: str, new_set_id: str):
        """
        Moves a entity with given ID to a new set.

        Args:
            id_ (str): entity ID.
            old_set_id (str): old entity set ID.
            new_set_id (str): new entity set ID.
        """
        params = {"oldSetId": old_set_id, "newSetId": new_set_id}
        self.request("POST", "/".join((self.name, id_, "move-to-set")), params=params, headers=self.headers)
