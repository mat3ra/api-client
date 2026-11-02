import json
import os

import requests

from . import BaseEndpoint
from .enums import DEFAULT_API_VERSION, SECURE


class FileEndpoints(BaseEndpoint):
    """
    File endpoints.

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
        storage_session (requests.Session): session for the pre-signed storage URLs.
    """

    def __init__(self, host, port, account_id, auth_token, version=DEFAULT_API_VERSION, secure=SECURE, **kwargs):
        super(FileEndpoints, self).__init__(host, port, version, secure, **kwargs)
        self.name = "files"
        self.headers = self.get_headers(account_id, auth_token)
        self.storage_session = requests.Session()

    def signed_urls(self, names, operation="getObject", measurement_id=None):
        """
        Returns pre-signed URLs for the given files.

        Args:
            names (list[str]): file names, relative to the account's folder, or to the measurement's when given.
            operation (str): getObject to download a file, putObject to upload one.
            measurement_id (str): ID of the measurement the files belong to.

        Returns:
            list: [{"key": str, "signedUrl": str, "bucket": str, "region": str, "provider": str}]
        """
        data = {"names": names, "operation": operation}
        if measurement_id:
            data["measurementId"] = measurement_id
        return self.request("POST", "/".join((self.name, "signed-urls")), data=json.dumps(data), headers=self.headers)

    def put(self, path, key, signed_file=None):
        """
        Uploads a given file to the account's folder through a pre-signed URL.

        Args:
            path (str): path to the file to upload.
            key (str): the name signed_file was made for; signed in the account's folder when signed_file is not given.
            signed_file (dict): the putObject entry `signed_urls` returned for the key; requested when not given.

        Returns:
            str: the key the file is stored under.
        """
        signed_file = signed_file or self.signed_urls([key], "putObject")[0]
        with open(path, "rb") as file_:
            response = self.storage_session.put(
                signed_file["signedUrl"],
                data=file_ if os.path.getsize(path) else b"",
                timeout=self.conn.session.timeout,
            )
        response.raise_for_status()
        return signed_file["key"]
