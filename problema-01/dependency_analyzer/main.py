import requests
import json
from datetime import datetime


def make_api_request(url: str, method: str = "GET", body: str = None) -> dict:
    """Performs an API request to the specified URL with the given method and body.

    Currently, the function supports only "GET" and "POST" methods.
    For "GET", the request body is ignored. For "POST", the body is sent as request data.

    In the future, the function can be expanded to support other HTTP methods, such as "PUT", "DELETE", etc.,
    and to handle different types of request body (for example, JSON, form data, etc.).
    Additionally, error handling can be added to deal with API error responses or connection failures.

    Args:
        url (str): The URL to which the API request will be made.
        method (str, optional): The HTTP method to use for the request (e.g., "GET", "POST"). Defaults to "GET".
        body (str, optional): The body of the request, if applicable (e.g., for POST requests). Defaults to None.

    Returns:
        dict: A dictionary containing the response from the API request.
    """
    if method == "GET":
        response = requests.get(url)
    elif method == "POST":
        response = requests.post(url, data=body)

    return response.json()


def parse_pypi_releases(pypi_api_response: dict) -> list:
    """Parsing releases from the PyPI API response.

    This function extracts relevant metadata from each release available in the PyPI response.
    The input dictionary contains a "releases" key, which maps version strings to lists of file metadata.
    Each release may have zero or more files associated with it.

    Processing logic:
    1. Iterates over all version keys in the "releases" dictionary.
    2. For each version, retrieves the list of file metadata dictionaries.
    3. Skips versions with empty file lists (releases without artifacts).
    4. For versions with files, extracts the first file metadata dictionary.
    5. Constructs a cleaned dictionary containing only version, upload timestamp, and file size.
    6. Appends the cleaned dictionary to the output list.

    Args:
        pypi_api_response (dict): The JSON response from the PyPI API containing package metadata and releases.

    Returns:
        list: A list of dictionaries, each containing:
            - version (str): Release version string (e.g., "1.0.0")
            - upload_time_iso_8601 (str): ISO 8601 formatted upload timestamp
            - file_size (int): File size in bytes
    """

    parsed_releases = []

    for key in pypi_api_response["releases"].keys():
        raw_metadata = pypi_api_response["releases"].get(key)
        if len(raw_metadata) < 1:
            continue
        file_metadata = raw_metadata[0]
        parsed_releases.append(
            {
                "version": key,
                "upload_time_iso_8601": file_metadata["upload_time_iso_8601"],
                "file_size": file_metadata["size"],
            }
        )

    return parsed_releases


def sort_releases_by_date(parsed_releases_list: list) -> list:
    """Sorting releases by upload date (most recent first).

    Args:
        parsed_releases_list (list): List of parsed releases from parse_pypi_releases().

    Returns:
        list: Same list, sorted by upload_time from newest to oldest.
    """
    sorted_releases = sorted(
        parsed_releases_list,
        key=lambda release: datetime.fromisoformat(
            release["upload_time_iso_8601"].replace("Z", "+00:00")
        ),
        reverse=True,
    )
    return sorted_releases


def main():
    print("---------------------------------")
    print("Hello from dependency-analyzer!")
    print("---------------------------------")
    library_name = "numpy"

    pypi_response = make_api_request(f"https://pypi.org/pypi/{library_name}/json")
    print(json.dumps(pypi_response, indent=4))
    exit(0)
    parsed_releases = parse_pypi_releases(pypi_response)
    sorted_releases = sort_releases_by_date(parsed_releases)
    # print(
    #     f"Versions of the '{library_name}' package sorted by upload date (most recent first):"
    # )
    # for version in sorted_releases:
    #     print(f"Version: {version['version']}")


if __name__ == "__main__":
    main()
