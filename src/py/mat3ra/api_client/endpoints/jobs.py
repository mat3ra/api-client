import json
from typing import List, Optional

from .entity import EntityEndpoint
from .enums import DEFAULT_API_VERSION, SECURE
from .mixins.page import EntityPageEndpointsMixin
from .mixins.set import EntitySetEndpointsMixin


class JobEndpoints(EntitySetEndpointsMixin, EntityPageEndpointsMixin, EntityEndpoint):
    """
    Job endpoints.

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

    page_path = "/{entity[owner][slug]}/projects/{entity[_project][slug]}/jobs/{entity[_id]}"

    def __init__(self, host, port, account_id, auth_token, version=DEFAULT_API_VERSION, secure=SECURE, **kwargs):
        super(JobEndpoints, self).__init__(host, port, account_id, auth_token, version, secure, **kwargs)
        self.name = "jobs"

    def create(self, config, owner_id=None):
        """
        Creates a new job.

        The server takes the workflow as a full document (the job keeps a snapshot of it), so a workflow given only
        by its `_id` is fetched and embedded first.

        Args:
            config (dict): job config.
            owner_id (str): owner ID. Job is created under user's default account if not specified.

        Returns:
             dict: new job.
        """
        workflow = config.get("workflow")
        if isinstance(workflow, dict) and "_id" in workflow and "subworkflows" not in workflow:
            workflow_document = self.request("GET", "/".join(("workflows", workflow["_id"])), headers=self.headers)
            config = {**config, "workflow": workflow_document}
        return super(JobEndpoints, self).create(config, owner_id)

    def submit(self, id_: str):
        """
        Submits a given job.

        Args:
            id_ (str): job ID.
        """
        self.request("POST", "/".join((self.name, id_, "submit")), headers=self.headers)

    def purge(self, id_):
        """
        Purges a given job.

        Args:
            id_ (str): job ID.
        """
        self.request("POST", "/".join((self.name, id_, "purge")), headers=self.headers)

    def terminate(self, id_: str):
        """
        Terminates a given job.

        Args:
            id_ (str): job ID.
        """
        self.request("POST", "/".join((self.name, id_, "terminate")), headers=self.headers)

    def estimate_charge(self, config) -> dict:
        """
        Estimates the charge of a job from its config, without creating the job.

        Args:
            config (dict): job config, as for create.

        Returns:
            dict: {"estimate": {...}, "price": {...}, "units": [...]}.
        """
        return self.request("POST", "/".join((self.name, "estimate")), data=json.dumps(config), headers=self.headers)

    def build_config(
        self, material_ids, workflow_id, project_id, owner_id, name, compute=None, is_multi_material=False
    ):
        """
        Returns a job config based on the given parameters.

        Args:
            material_ids (list): list of material IDs.
            workflow_id (str): workflow ID.
            project_id (str): project ID.
            owner_id (str): owner ID. Optional, may be None; the job is created under the user's default account then.
            name (str): job name
            compute (dict): job compute configuration. Default config is used if not passed.
            is_multi_material (bool): whether the job is multi-material. Defaults to False.

        Returns:
            dict
        """
        config = {
            "_project": {"_id": project_id},
            "workflow": {"_id": workflow_id},
            "name": name,
        }

        if owner_id:
            config["owner"] = {"_id": owner_id}

        if compute:
            config.update({"compute": compute})
        if is_multi_material:
            config.update({"_materials": [{"_id": id} for id in material_ids]})
        else:
            config.update({"_material": {"_id": material_ids[0]}})
        return config

    def build_compute_config(
        self,
        cluster: str,
        ppn: int = 1,
        nodes: int = 1,
        queue: str = "D",
        time_limit: str = "01:00:00",
        notify: str = "abe",
    ):
        """
        Returns job compute configuration.

        Args:
            cluster (str): cluster FQDN.
            ppn (int): processors per node.
            nodes (int): number of nodes.
            queue (str): queue name.
            time_limit (str): human walltime. Defaults to one hour.
            notify (str): RMS notification directives. Defaults to "abe" to receive email on abort, begin and end.

        Returns:
            dict
        """
        return {
            "ppn": ppn,
            "nodes": nodes,
            "queue": queue,
            "timeLimit": time_limit,
            "notify": notify,
            "cluster": {"fqdn": cluster},
            "arguments": {},
        }

    def create_by_ids(
        self,
        materials: List[dict],
        workflow_id: str,
        project_id: str,
        prefix: str,
        owner_id: Optional[str] = None,
        compute: Optional[dict] = None,
    ):
        """
        Creates jobs from the given materials

        Args:
            materials (list[dict]): list of materials, each a dict with `_id` and `formula`.
            workflow_id (str): workflow ID.
            project_id (str): project ID, from the projects list.
            prefix (str): job prefix.
            owner_id (str, optional): owner ID. Jobs are created under user's default account if not specified.
            compute (dict, optional): compute configuration, from `build_compute_config`.

        Returns:
            list: List of created jobs.
        """
        jobs = []
        for material in materials:
            job_name = " ".join((prefix, material["formula"]))
            job_config = self.build_config([material["_id"]], workflow_id, project_id, owner_id, job_name, compute)
            jobs.append(self.create(job_config))
        return jobs

    def get_presigned_urls(self, id_, files):
        """
        Returns presigned URLS to upload given job files.

        Args:
            id_ (str): job ID.
            files (list): list of paths relative to the job working directory.

        Returns:
            list: [{"file": "", "URL": ""}]
        """
        data = json.dumps({"files": files})
        response = self.request("POST", "/".join((self.name, id_, "presigned-urls")), data=data, headers=self.headers)
        return response["presignedURLs"]

    def list_files(self, id_: str):
        """
        Returns a list of job files.

        Args:
            id_ (str): job ID.

        Returns:
            list: [{"key": str, "path": str, "signedUrl": str, "bucket": str, "region": str, "provider": str}]
        """
        response = self.request("GET", "/".join(("jobs", id_, "files")), headers=self.headers)
        return response

    def read_file(self, id_: str, path: str, tail_lines: Optional[int] = None):
        """
        Returns a job file, the output file where a calculation's errors are written; for a long output, such as a
        large pw.x .out, pass tail_lines.

        Args:
            id_ (str): job ID.
            path (str): file path in the job's folder, as `path` in `list_files`, e.g. "pw_scf.out".
            tail_lines (int): if given, only this many lines, counted from the end of the file; at least 1.

        Returns:
            str
        """
        signed_url_by_path = {file["path"]: file["signedUrl"] for file in self.list_files(id_)}
        if path not in signed_url_by_path:
            raise ValueError(f"No file {path} in job {id_}; files: {', '.join(signed_url_by_path)}")
        with self.conn:
            self.conn.request("GET", signed_url_by_path[path])
            text = self.conn.text()
            return text if tail_lines is None else "\n".join(text.splitlines()[-tail_lines:])

    def get_summary(self, id_: str):
        """
        Returns a job in one line: material · workflow · cluster FQDN and queue · nodes × cores per node · time limit.

        Args:
            id_ (str): job ID.

        Returns:
            str: e.g. "Benzene · NWChem Frequency · master-production-20250821-cluster-001.mat3ra.com D · 1 × 2 cores ·
                01:00:00".
        """
        job = self.get(id_)
        material_id = (job.get("_materials") or [job["_material"]])[0]["_id"]
        material = self.request("GET", "/".join(("materials", material_id)), headers=self.headers)
        compute = job["compute"]
        return (
            f"{material['name']} · {job['workflow']['name']} · {compute['cluster']['fqdn']} {compute['queue']} · "
            f"{compute['nodes']} × {compute['ppn']} cores · {compute['timeLimit']}"
        )

    def insert_output_files(self, id_, data):
        """
        Inserts job output files.
        Implements https://docs.mat3ra.com/api/#!/Job/post_jobs_id_output_files

        Args:
            id_ (str): job ID.

        Returns:
            None

        """
        self.request("POST", "/".join(("jobs", id_, "output-files")), data=data, headers=self.headers)
