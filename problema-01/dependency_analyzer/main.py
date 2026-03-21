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
    """Parses the releases from the PyPI API response.

    Args:
        pypi_api_response (dict): The JSON response from the PyPI API.

    Returns:
        list: A list of parsed releases with version, upload_time, and file_size.
    """
    parsed_releases = []
    for release_version_string, release_files_list in pypi_api_response[
        "releases"
    ].items():
        if not release_files_list:
            continue

        for file_metadata in release_files_list:
            # print(f"  Upload time: {file_metadata['upload_time']}")
            # print(f"  File size: {file_metadata['size']} bytes")

            parsed_releases.append(
                {
                    "version": release_version_string,
                    "upload_time": file_metadata["upload_time"],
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
            release["upload_time"].replace("Z", "+00:00")
        ),
        reverse=True,
    )
    return sorted_releases


def main():
    print("---------------------------------")
    print("Hello from dependency-analyzer!")
    print("---------------------------------")
    
    pypi_response = make_api_request("https://pypi.org/pypi/requests/json")
    parsed_releases = parse_pypi_releases(pypi_response)
    sorted_releases = sort_releases_by_date(parsed_releases)
    print("Sorted releases (most recent first):")
    for release in sorted_releases:
        print(f"Version: {release['version']}")


if __name__ == "__main__":
    main()
