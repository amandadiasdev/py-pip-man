from py_pip_man.core.parsers.dependencies.requirements_parser import parse

"""This module contains tests for the requirements.txt parser. It verifies that:

- Packages are correctly extracted from the file content.
- Version specifiers are properly parsed and associated with the correct package.
- Comments and empty lines are ignored during parsing.
- Package names are normalized by replacing hyphens with underscores.
- An empty file results in an empty set of modules.

 How to run the tests:
 Entire tests: python -m pytest tests/
 Single test: python -m pytest tests/test_requirements_parser.py::test_parse_requirements
 Check tests details: python -m pytest tests/ -v
 
    """


def test_parse_requirements():
    content = "requests==2.31.0"
    result = parse("requirements.txt", content)
    assert "requests" in result["modules"]


def test_extracts_version():
    content = "flask>=2.0\n"
    result = parse("requirements.txt", content)
    assert result["symbols"]["flask"]["version"] == "2.0"


def test_ignores_comments():
    content = "# comment\nrequests==2.31.0\n"
    result = parse("requirements.txt", content)
    assert "requests" in result["modules"]
    assert len(result["modules"]) == 1


def test_normalizes_hyphen_to_underscore():
    content = "my-package==1.0\n"
    result = parse("requirements.txt", content)
    assert "my_package" in result["modules"]


def test_empty_file_returns_empty_modules():
    result = parse("requirements.txt", "")
    assert len(result["modules"]) == 0
