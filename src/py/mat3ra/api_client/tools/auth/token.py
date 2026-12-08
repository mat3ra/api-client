"""OIDC token requests, token data in the environment, and the file-based token cache."""

import json
import os
import time
from typing import Optional

import requests
from mat3ra.api_client import ACCESS_TOKEN_ENV_VAR
from mat3ra.utils.file import get_file_content, write_file_content

from .settings import (
    FORM_HEADERS,
    OIDC_TOKEN_CACHE_FILENAME,
    OIDC_TOKEN_EXPIRY_BUFFER_SECONDS,
    REFRESH_TOKEN_ENV_VAR,
    TOKEN_REQUEST_TIMEOUT_SECONDS,
)


async def read_token_cache() -> dict:
    """
    Reads the token cache file.

    Returns:
        dict: Token entries keyed by OIDC URL; empty when the file is missing or is not valid JSON.

    Raises:
        OSError: If the file exists but cannot be read.
    """
    try:
        return json.loads(get_file_content(OIDC_TOKEN_CACHE_FILENAME))
    except json.JSONDecodeError:
        return {}


async def write_token_cache(cache: dict) -> None:
    """
    Writes the token cache file, creating its directory when needed.

    Args:
        cache (dict): Token entries keyed by OIDC URL.

    Returns:
        None.

    Raises:
        OSError: If the directory or the file cannot be written.
        TypeError: If `cache` is not JSON serializable.
    """
    os.makedirs(os.path.dirname(OIDC_TOKEN_CACHE_FILENAME), exist_ok=True)
    write_file_content(OIDC_TOKEN_CACHE_FILENAME, json.dumps(cache))


def add_token_to_cache(cache: dict, oidc_url: str, token_data: dict) -> None:
    """
    Sets the cache entry of `oidc_url` to a copy of `token_data` with `expires_at`, in epoch seconds, added.

    Args:
        cache (dict): Token entries keyed by OIDC URL; changed in place.
        oidc_url (str): OIDC URL the token was issued by.
        token_data (dict): Token response; `expires_in` seconds (default 3600) set `expires_at`.

    Returns:
        None.

    Raises:
        Does not raise.
    """
    entry = dict(token_data)
    entry["expires_at"] = time.time() + entry.get("expires_in", 3600)
    cache[oidc_url] = entry


def get_token_from_cache(cache: dict, oidc_url: str) -> Optional[dict]:
    """
    The cached token entry of `oidc_url`, unless it expires within five minutes.

    Args:
        cache (dict): Token entries keyed by OIDC URL.
        oidc_url (str): OIDC URL the token was issued by.

    Returns:
        dict, optional: The entry, or None when there is none or it is about to expire.

    Raises:
        Does not raise.
    """
    entry = cache.get(oidc_url)
    if not entry or entry.get("expires_at", 0) <= time.time() + OIDC_TOKEN_EXPIRY_BUFFER_SECONDS:
        return None
    return entry


def store_token_data_in_environment(token_data: dict) -> None:
    """
    Puts the access token, and the refresh token when there is one, in the process environment.

    Args:
        token_data (dict): Token response.

    Returns:
        None.

    Raises:
        KeyError: If `token_data` has no `access_token`.
    """
    os.environ[ACCESS_TOKEN_ENV_VAR] = token_data["access_token"]
    if "refresh_token" in token_data:
        os.environ[REFRESH_TOKEN_ENV_VAR] = token_data["refresh_token"]


def get_token_request_form_data(client_id: str, device_code: str) -> dict:
    """
    Form data of the device-code grant request to the token endpoint.

    Args:
        client_id (str): OAuth client identifier.
        device_code (str): Device code returned by `request_device_flow_state`.

    Returns:
        dict: The form data.

    Raises:
        Does not raise.
    """
    return {
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        "device_code": device_code,
        "client_id": client_id,
        "redirect_uris": [],
        "response_types": [],
        "token_endpoint_auth_method": "none",
    }


def get_token_data_from_response(status: int, response_data: dict) -> dict:
    """
    Token data of a confirmed device login; empty while the login is pending.

    Raises:
        Exception: If the login failed, i.e. a status below 500 other than 200, `authorization_pending` or `slow_down`.
    """
    if status != 200 and status < 500 and response_data.get("error") not in ("authorization_pending", "slow_down"):
        raise Exception(f"Device login failed ({status}): {response_data.get('error')}.")
    return response_data if status == 200 else {}


def request_token_data(token_url: str, form_data: dict) -> dict:
    """
    Posts `form_data` to the token endpoint.

    Args:
        token_url (str): Token endpoint URL.
        form_data (dict): Form data, e.g. from `get_token_request_form_data`.

    Returns:
        dict: Token data of a confirmed device login; empty while the login is pending or the server answers 5xx.

    Raises:
        Exception: If the login failed, as in `get_token_data_from_response`.
        requests.RequestException: If the request fails or times out.
    """
    response = requests.post(token_url, data=form_data, headers=FORM_HEADERS, timeout=TOKEN_REQUEST_TIMEOUT_SECONDS)
    return get_token_data_from_response(response.status_code, response.json() if response.status_code < 500 else {})
