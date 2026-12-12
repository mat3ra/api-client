from .entity import EntityEndpoint
from .enums import DEFAULT_API_VERSION, SECURE


class ChargeEndpoints(EntityEndpoint):
    """
    Charge endpoints.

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
        user_id (str): user ID.
        auth_token (str): authentication token.
        headers (dict): default HTTP headers.
    """

    def __init__(self, host, port, account_id, auth_token, version=DEFAULT_API_VERSION, secure=SECURE, **kwargs):
        super(ChargeEndpoints, self).__init__(host, port, account_id, auth_token, version, secure, **kwargs)
        self.name = "charges"

    def delete(self, id_):
        raise NotImplementedError

    def update(self, id_, modifier):
        raise NotImplementedError

    def create(self, config):
        raise NotImplementedError

    def get_by_job(self, cluster_job_id: str):
        """
        Returns the charge of a job.

        Args:
            cluster_job_id (str): cluster job ID, the job's `compute.cluster.jid`.

        Returns:
             dict: charge, or None if the job has none yet.
        """
        return next(iter(self.list(query={"jid": cluster_job_id})), None)
