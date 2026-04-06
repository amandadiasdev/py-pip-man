import requests

# Base URL for the PyPI JSON API
PYPI_BASE_URL = "https://pypi.org/pypi"
TIMEOUT = 10

# Mapping to locate specific data within the PyPI JSON structure
PYPI_ATTRIBUTE_MAP = {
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
}

def make_api_request(url: str, method: str = "GET", body: str = None) -> dict:
    """
    Performs an HTTP request to the PyPI API with detailed error handling.

    Args:
        url:    The full URL for the API endpoint.
        method: The HTTP method to use (default is "GET").
        body:   The request body for POST methods (default is None).

    Returns:
        A dictionary containing the JSON response, or {} if the request fails.
    """
    try:
        if method == "GET":
            response = requests.get(url, timeout=TIMEOUT)
        elif method == "POST":
            response = requests.post(url, data=body, timeout=TIMEOUT)
        else:
            return {}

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
    Fetches comprehensive package data and injects reporting metrics.

    In addition to standard PyPI data, this function attaches 'pkg_size' 
    and 'pkg_upload_date' for the specified or latest version.

    Args:
        package_name: Name of the package (e.g., "pandas").
        version:      Specific version to retrieve. If None, fetches the latest.

    Returns:
        Dictionary with package data and custom metrics, or {} on failure.
    """
    url = f"{PYPI_BASE_URL}/{package_name}/{version}/json" if version else f"{PYPI_BASE_URL}/{package_name}/json"

    data = make_api_request(url)
    if not data:
        return {}

    # Determine which version's metrics should be extracted
    target_version = version if version else data.get("info", {}).get("version")
    
    # Extract file size and release date for the dependency report
    releases = data.get("releases", {})
    files = releases.get(target_version, [])
    
    if files:
        data["pkg_size"] = files[0].get("size", 0)
        data["pkg_upload_date"] = files[0].get("upload_time_iso_8601", "")
    else:
        data["pkg_size"] = 0
        data["pkg_upload_date"] = ""

    # Attach a simple list of all available version strings
    data["versions"] = list(releases.keys())
    
    return data

def get_latest_version(package_name: str) -> str:
    """
    Retrieves the most recent version string for a given package.

    Args:
        package_name: Name of the package.

    Returns:
        The latest version number (e.g., "1.2.3") or "" if not found.
    """
    data = get_info(package_name)
    return get_attribute(data, "last_version")

def list_versions(package_name: str) -> list:
    """
    Lists all available version numbers for a package.

    Args:
        package_name: Name of the package.

    Returns:
        A list of version strings. Returns [] if the package is not found.
    """
    data = get_info(package_name)
    return data.get("versions", []) if data else []

def get_attribute(data: dict, attribute: str) -> str:
    """
    Extracts a specific attribute from the package data using a predefined map.

    Args:
        data:      The package data dictionary.
        attribute: The friendly name of the attribute (e.g., "license").

    Returns:
        The attribute value as a string, or "" if the path does not exist.
    """
    path = PYPI_ATTRIBUTE_MAP.get(attribute)
    if not path:
        return ""

    try:
        current = data
        for key in path.split("."):
            # Safe navigation using .get() to prevent crashes on missing keys
            current = current.get(key, {})
        
        return str(current) if current != {} else ""
    except Exception:
        return ""