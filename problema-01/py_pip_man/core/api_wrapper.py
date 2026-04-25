"""
PyPI REST API wrapper.

Fetches package information from the official Python package repository (pypi.org).
Makes requests to the public PyPI API and returns the data as plain Python
dictionaries, with no external dependencies beyond 'requests'.
"""

import requests
from typing import Dict, Any
from datetime import datetime

PYPI_BASE_URL = "https://pypi.org/pypi"
TIMEOUT = 10
PYPI_ATTRIBUTE_MAP: Dict[str, str] = {
    "name": "info.name",
    "last_version": "info.version",
    "summary": "info.summary",
    "author": "info.author",
    "author_email": "info.author_email",
    "license": "info.license",
    "home_page": "info.home_page",
    "requires_python": "info.requires_python",
    "dependencies": "info.requires_dist",
    "keywords": "info.keywords",
}


def make_api_request(url: str, method: str = "GET", body: str = None) -> dict:
    """
    Sends an HTTP request to the given URL and returns the response as a dictionary.

    Accepts GET (fetch data) and POST (send data) methods.
    Returns an empty dictionary if the request fails for any reason:
    server error, package not found, no connection, or request timeout.

    Args:
        url:    Full address to send the request to.
        method: HTTP method to use. Default: "GET".
        body:   Content to send in the request body (POST only).

    Returns:
        Dictionary with the data returned by the API, or {} on failure.
    """
    if method not in {"GET", "POST"}:
        raise ValueError(f"Unsupported HTTP method: '{method}'")

    try:
        if method == "GET":
            response = requests.get(url, timeout=TIMEOUT)
        else:
            response = requests.post(url, data=body, timeout=TIMEOUT)

        response.raise_for_status()
        return response.json()

    except requests.exceptions.HTTPError as e:
        print(f"[API ERROR] HTTP failure accessing {url}: {e}")
    except requests.exceptions.ConnectionError:
        print(f"[API ERROR] Connection error. Please check your internet access.")
    except requests.exceptions.Timeout:
        print(f"[API ERROR] The request timed out for {url}.")
    except Exception as e:
        print(f"[API ERROR] An unexpected error occurred: {e}")

    return {}


def get_info(package_name: str, version: str | None = None) -> dict:
    """
    Fetches all available information for a package from PyPI.

    When no version is provided, returns data for the latest release.

    Args:
        package_name: Package name. Example: "requests", "flask".
        version:      Specific version to fetch. Example: "2.28.0".
                      If not provided, fetches the latest version.

    Returns:
        Dictionary with the package data, or {} if the package is not found.
    """
    url = (
        f"{PYPI_BASE_URL}/{package_name}/{version}/json"
        if version
        else f"{PYPI_BASE_URL}/{package_name}/json"
    )

    data = make_api_request(url)
    if not data:
        return {}
    return data


def get_latest_version(package_name: str) -> str:
    """
    Returns the latest version available for a package on PyPI.

    Useful for comparing against the installed version to check for updates.

    Args:
        package_name: Package name. Example: "requests", "flask".

    Returns:
        String with the latest version number. Example: "2.31.0".
        Returns "" if the package is not found or the request fails.
    """
    data = get_info(package_name)
    if not data:
        return ""
    return get_attribute(data, "last_version")


def get_attribute(data: dict, attribute: str) -> str:
    """
    Extracts a specific field from a package data dictionary.

    Uses PYPI_ATTRIBUTE_MAP to translate friendly names (such as "name" or
    "last_version") into the real paths inside the PyPI data structure.

    Args:
        data:      Dictionary returned by get_info().
        attribute: Name of the desired field. Must be a key in PYPI_ATTRIBUTE_MAP.

    Returns:
        Field value as a string. Returns "" if the field is missing from the data.

    Raises:
        KeyError: If the attribute name does not exist in PYPI_ATTRIBUTE_MAP.
    """
    path = PYPI_ATTRIBUTE_MAP.get(attribute)
    if path is None:
        available = ", ".join(PYPI_ATTRIBUTE_MAP.keys())
        raise KeyError(f"Attribute '{attribute}' not found. Available: {available}")

    try:
        result = data
        for key in path.split("."):
            result = result[key]
        return str(result) if result is not None else ""
    except (KeyError, TypeError):
        return ""


def get_dependency_metrics(
    package_name: str, version: str | None = None
) -> Dict[str, Any]:
    """
    Retrieves size and age metrics for a given package version from PyPI.
    """
    data = get_info(package_name)
    if not data:
        return {"size_kb": 0.0, "age_days": 0, "upload_time": None}

    clean_version = version
    if version and any(c in version for c in ["=", ">", "<", "^", "~"]):
        clean_version = data.get("info", {}).get("version")
    else:
        clean_version = version or data.get("info", {}).get("version")

    releases = data.get("releases", {})
    target_releases = releases.get(clean_version, [])

    if not target_releases:
        clean_version = data.get("info", {}).get("version")
        target_releases = releases.get(clean_version, [])

    if not target_releases:
        return {"size_kb": 0.0, "age_days": 0, "upload_time": None}

    file_info = max(target_releases, key=lambda r: r.get("size", 0))
    size_kb = round(file_info.get("size", 0) / 1024, 2)

    upload_time_str = file_info.get("upload_time_iso_8601") or file_info.get(
        "upload_time"
    )

    age_days = 0
    age_hours = 0
    if upload_time_str:
        dt = datetime.fromisoformat(upload_time_str.replace("Z", "+00:00"))
        delta = datetime.now(dt.tzinfo) - dt
        age_days = delta.days
        age_hours = int(delta.total_seconds() // 3600)

    return {
        "size_kb": size_kb,
        "age_days": age_days,
        "age_hours": age_hours,
        "upload_time": upload_time_str,
    }
