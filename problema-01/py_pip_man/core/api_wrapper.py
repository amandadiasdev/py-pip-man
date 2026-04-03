"""
PyPI REST API wrapper.

Fetches package information from the official Python package repository (pypi.org).
Makes requests to the public PyPI API and returns the data as plain Python
dictionaries, with no external dependencies beyond 'requests'.
"""

import requests
from datetime import datetime
from typing import Dict

PYPI_BASE_URL = "https://pypi.org/pypi"
TIMEOUT = 10

PYPI_ATTRIBUTE_MAP: Dict[str, str] = {
    "name":            "info.name",
    "last_version":    "info.version",
    "summary":         "info.summary",
    "author":          "info.author",
    "author_email":    "info.author_email",
    "license":         "info.license",
    "home_page":       "info.home_page",
    "requires_python": "info.requires_python",
    "dependencies":    "info.requires_dist",
    "keywords":        "info.keywords",
    "all_versions":    "versions",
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
    try:
        if method == "GET":
            response = requests.get(url, timeout=TIMEOUT)
        elif method == "POST":
            response = requests.post(url, data=body, timeout=TIMEOUT)
        else:
            raise ValueError(f"Unsupported HTTP method: '{method}'")

        response.raise_for_status()
        return response.json()

    except (requests.HTTPError, requests.ConnectionError, requests.Timeout):
        return {}


def get_info(package_name: str, version: str | None = None) -> dict:
    """
    Fetches all available information for a package from PyPI.

    When no version is provided, returns data for the latest release.
    The result already includes the full list of available versions, sorted
    from newest to oldest, under the "versions" key.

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

    data["versions"] = parse_pypi_releases(data.get("releases", {}))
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


def list_versions(package_name: str) -> list:
    """
    Returns all available versions of a package on PyPI.

    The list is sorted from newest to oldest, with the release date
    and file size included for each version.

    Args:
        package_name: Package name. Example: "requests", "flask".

    Returns:
        List of dictionaries with keys "version", "upload_time_iso_8601"
        and "file_size". Returns [] if the package is not found.
    """
    data = get_info(package_name)
    if not data:
        return []
    return data.get("versions", [])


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
        raise KeyError(
            f"Attribute '{attribute}' not found. Available: {available}"
        )

    try:
        result = data
        for key in path.split("."):
            result = result[key]
        return str(result) if result is not None else ""
    except (KeyError, TypeError):
        return ""


def parse_pypi_releases(releases: dict) -> list:
    """
    Converts the raw PyPI releases dictionary into a clean, organised list.

    PyPI returns versions in a complex format: each version may have multiple
    files available (e.g. .whl, .tar.gz). This function simplifies that by
    extracting only the essential information from the first file of each
    version, and skipping versions that have no files.

    The resulting list is sorted from newest to oldest.

    Args:
        releases: Dictionary in the format {version: [list of files]},
                  equivalent to the "releases" field in the PyPI response.

    Returns:
        List of dictionaries with keys "version", "upload_time_iso_8601"
        and "file_size", sorted from newest to oldest.
    """
    parsed_releases = []

    for version_key, files_metadata in releases.items():
        if not files_metadata:
            continue
        file_metadata = files_metadata[0]
        parsed_releases.append({
            "version":              version_key,
            "upload_time_iso_8601": file_metadata.get("upload_time_iso_8601", ""),
            "file_size":            file_metadata.get("size", 0),
        })

    return sort_releases_by_date(parsed_releases)


def sort_releases_by_date(releases: list) -> list:
    """
    Sorts a list of releases from newest to oldest.

    Uses the upload date of each release as the sorting criterion.
    Releases with a missing or invalid date are placed at the end of the list.

    Args:
        releases: List of dictionaries in the format returned by parse_pypi_releases().

    Returns:
        New list sorted from newest to oldest.
    """
    def parse_date(release: dict) -> datetime:
        raw = release.get("upload_time_iso_8601", "")
        if not raw:
            return datetime.min
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))

    return sorted(releases, key=parse_date, reverse=True)