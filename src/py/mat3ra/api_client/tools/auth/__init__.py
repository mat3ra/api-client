import webbrowser

import requests
from mat3ra.api_client import CLIENT_ID, SCOPE, APIClient, APIEnv, build_oidc_base_url

from .token import (
    add_token_to_cache,
    get_token_from_cache,
    get_token_request_form_data,
    read_token_cache,
    request_token_data,
    store_token_data_in_environment,
    write_token_cache,
)

device_flow_state_by_oidc_base_url = {}


def build_oidc_base_url_from_env() -> str:
    """
    Builds the OIDC base URL of the platform named by the API_HOST, API_PORT and API_SECURE environment variables.

    Returns:
        str: The OIDC base URL.

    Raises:
        pydantic.ValidationError: If one of those variables has a value of the wrong type, e.g. a non-numeric API_PORT.
    """
    environment = APIEnv.from_env()
    return build_oidc_base_url(environment.host, environment.port, environment.secure)


def request_device_flow_state(oidc_base_url: str, client_id: str, scope: str) -> dict:
    """
    Request an OAuth/OIDC Device Authorization flow state.

    Args:
        oidc_base_url: Base OIDC URL.
        client_id: OAuth client identifier for the device flow.
        scope: Space-separated scopes to request (e.g. "openid profile email").

    Returns:
        A dict with device_code, user_code, verification_uri_complete,
        polling_interval_seconds, expires_in_seconds.

    Raises:
        requests.HTTPError: If the device authorization endpoint answers with an error status.
        requests.RequestException: If the request fails or times out.
        KeyError: If the response carries no device_code, user_code or verification_uri.
    """
    device_response = requests.post(
        f"{oidc_base_url}/device/auth",
        data={"client_id": client_id, "scope": scope},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=10,
    )
    device_response.raise_for_status()
    device_data = device_response.json()
    return {
        "device_code": device_data["device_code"],
        "user_code": device_data["user_code"],
        "verification_uri_complete": device_data.get("verification_uri_complete", device_data["verification_uri"]),
        "polling_interval_seconds": int(device_data.get("interval", 5)),
        "expires_in_seconds": int(device_data.get("expires_in", 600)),
    }


def start_device_login(oidc_base_url: str) -> dict:
    """
    Returns the pending device login's URL and code; requests a device login if none is pending and opens its page in
    the browser, when this machine has one.

    Args:
        oidc_base_url (str): Base OIDC URL.

    Returns:
        dict: verification_url and user_code.

    Raises:
        requests.HTTPError: If the device authorization endpoint answers with an error status.
        requests.RequestException: If the request fails or times out.
        KeyError: If the response carries no device_code, user_code or verification_uri.
    """
    if oidc_base_url not in device_flow_state_by_oidc_base_url:
        device_flow_state_by_oidc_base_url[oidc_base_url] = request_device_flow_state(oidc_base_url, CLIENT_ID, SCOPE)
        webbrowser.open(device_flow_state_by_oidc_base_url[oidc_base_url]["verification_uri_complete"])
    device_flow_state = device_flow_state_by_oidc_base_url[oidc_base_url]
    return {
        "verification_url": device_flow_state["verification_uri_complete"],
        "user_code": device_flow_state["user_code"],
    }


async def finish_device_login(oidc_base_url: str) -> None:
    """
    Requests the pending device login's token once; caches it if confirmed, keeps the login pending otherwise.

    Args:
        oidc_base_url (str): Base OIDC URL.

    Raises:
        KeyError: If no device login is pending for `oidc_base_url`.
        Exception: If the login failed, as in `get_token_data_from_response`.
        requests.RequestException: If the request fails or times out.
        OSError: If the token cache cannot be read or written.
    """
    device_flow_state = device_flow_state_by_oidc_base_url.pop(oidc_base_url)
    form_data = get_token_request_form_data(CLIENT_ID, device_flow_state["device_code"])
    token_data = request_token_data(f"{oidc_base_url}/token", form_data)
    if not token_data:
        device_flow_state_by_oidc_base_url[oidc_base_url] = device_flow_state
        return
    token_cache = await read_token_cache()
    add_token_to_cache(token_cache, oidc_base_url, token_data)
    await write_token_cache(token_cache)


async def login() -> dict:
    """
    Signs in to Mat3ra. Returns the account name when signed in. Otherwise it starts a device login, opens its page in
    this machine's browser if there is one, and returns the URL and code: give both to the user, then call again once
    they have confirmed.

    Returns:
        dict: account when signed in; verification_url and user_code otherwise.

    Raises:
        pydantic.ValidationError: If API_HOST, API_PORT or API_SECURE has a value of the wrong type.
        requests.RequestException: If a request to the OIDC endpoints fails or times out.
        Exception: If the login failed, as in `get_token_data_from_response`.
        OSError: If the token cache cannot be read or written.
    """
    oidc_base_url = build_oidc_base_url_from_env()
    if oidc_base_url in device_flow_state_by_oidc_base_url:
        await finish_device_login(oidc_base_url)
    token_data = get_token_from_cache(await read_token_cache(), oidc_base_url)
    if token_data is None:
        return start_device_login(oidc_base_url)
    store_token_data_in_environment(token_data)
    return {"account": APIClient.authenticate().my_account.name}
