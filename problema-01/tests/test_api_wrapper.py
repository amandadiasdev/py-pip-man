"""Tests for the API wrapper that interacts with the PyPI JSON API."""

import requests
from py_pip_man.core.api_wrapper import (
    make_api_request,
    get_info,
    get_latest_version,
    get_attribute,
)

"""This module contains tests for the API wrapper that interacts with the PyPI JSON API. It verifies that:
- The API wrapper correctly handles successful responses and various error conditions (HTTP errors, timeouts).
- The `get_info` function returns the expected package data or an empty dictionary when the package is not found.
- The `get_latest_version` function returns the correct version string or an empty string on failure.
- The `get_attribute` function retrieves the correct value for a given attribute or returns an empty string when the field is missing.

 How to run the tests:
 Entire tests: python -m pytest tests/
 Single test: python -m pytest tests/test_requirements_parser.py::test_parse_requirements
 Check tests details: python -m pytest tests/ -v
"""

FAKE_PYPI_RESPONSE = {
    "info": {
        "name": "requests",
        "version": "2.31.0",
        "summary": "Python HTTP for Humans.",
        "author": None,
        "author_email": "Kenneth Reitz <me@kennethreitz.org>",
        "license": "Apache-2.0",
        "home_page": None,
        "requires_python": ">=3.8",
        "requires_dist": ["urllib3"],
        "keywords": "http",
    }
}

PYPI_REQUESTS_URL = "https://pypi.org/pypi/requests/json"
PYPI_UNKNOWN_URL = "https://pypi.org/pypi/pacote-inexistente/json"


def test_make_api_request_returns_dict_on_success(mocker):
    mock_response = mocker.Mock()
    mock_response.json.return_value = FAKE_PYPI_RESPONSE
    mock_response.raise_for_status.return_value = None
    mocker.patch("requests.get", return_value=mock_response)

    result = make_api_request(PYPI_REQUESTS_URL)

    assert result == FAKE_PYPI_RESPONSE


def test_make_api_request_returns_empty_dict_on_http_error(mocker):
    mock_response = mocker.Mock()
    mock_response.raise_for_status.side_effect = requests.HTTPError()
    mocker.patch("requests.get", return_value=mock_response)

    result = make_api_request(PYPI_UNKNOWN_URL)

    assert result == {}


def test_make_api_request_returns_empty_dict_on_timeout(mocker):
    mocker.patch("requests.get", side_effect=requests.Timeout())

    result = make_api_request(PYPI_REQUESTS_URL)

    assert result == {}


def test_get_info_returns_package_data_on_success(mocker):
    mock_response = mocker.Mock()
    mock_response.json.return_value = FAKE_PYPI_RESPONSE
    mock_response.raise_for_status.return_value = None
    mocker.patch("requests.get", return_value=mock_response)

    result = get_info("requests")

    assert result["info"]["name"] == "requests"


def test_get_info_returns_empty_dict_for_unknown_package(mocker):
    mock_response = mocker.Mock()
    mock_response.raise_for_status.side_effect = requests.HTTPError()
    mocker.patch("requests.get", return_value=mock_response)

    result = get_info("pacote-inexistente")

    assert result == {}


def test_get_latest_version_returns_version_string(mocker):
    mock_response = mocker.Mock()
    mock_response.json.return_value = FAKE_PYPI_RESPONSE
    mock_response.raise_for_status.return_value = None
    mocker.patch("requests.get", return_value=mock_response)

    result = get_latest_version("requests")

    assert result == "2.31.0"


def test_get_latest_version_returns_empty_string_on_failure(mocker):
    mock_response = mocker.Mock()
    mock_response.raise_for_status.side_effect = requests.HTTPError()
    mocker.patch("requests.get", return_value=mock_response)

    result = get_latest_version("pacote-inexistente")

    assert result == ""


def test_get_attribute_returns_correct_value():
    result = get_attribute(FAKE_PYPI_RESPONSE, "name")

    assert result == "requests"


def test_get_attribute_returns_empty_string_when_field_is_missing():
    result = get_attribute({}, "name")

    assert result == ""


def test_get_attribute_raises_key_error_for_invalid_attribute():
    try:
        get_attribute(FAKE_PYPI_RESPONSE, "atributo_invalido")
        assert False, "Deveria ter lançado KeyError"
    except KeyError:
        pass
