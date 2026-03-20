import requests
import json


def request_api(url: str, method: str = "GET", body: str = None) -> dict:
    """Performs an API request to the specified
    URL with the given method and body.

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


def main():
    print("Hello from dependency-analyzer!")
    print(
        json.dumps(
            request_api(url="https://pypi.org/pypi/requests/json", method="GET"),
            indent=4,
        )
    )


if __name__ == "__main__":
    main()
