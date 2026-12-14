class EntityPageEndpointsMixin(object):
    """
    Endpoints of entities that have a page on the platform.

    Attributes:
        page_path (str): path of an entity's page, filled from the entity and the endpoint name.
    """

    page_path = "/{entity[owner][slug]}/{name}/{entity[_id]}"

    def get_page_url(self, id_: str):
        """
        Returns the address of the entity's page on the platform, to give the user.

        Args:
            id_ (str): entity ID.

        Returns:
            str: page URL.
        """
        return self.base_url + self.page_path.format(entity=self.get(id_), name=self.name)
