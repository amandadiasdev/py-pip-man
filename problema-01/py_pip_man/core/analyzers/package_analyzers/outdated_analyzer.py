"""
Outdated-package analyzer.

Compares declared requirements against installed versions and flags packages
that have a newer release available on PyPI.

This module intentionally has **no hard dependency** on ``pip`` internals —
it shells out to ``pip index versions`` so it works in any Python environment.
"""

from typing import Dict, List

from py_pip_man.core.api_wrapper import get_latest_version, get_dependency_metrics


def analyze(dependencies: List[Dict]) -> List[Dict]:
    """
    Identifies outdated dependencies by comparing the installed versions with the latest versions available on PyPI.

    The function expects a dictionary of dependencies with the following structure:
    {
        "<library_name>": "<installed_version>",
        ...
    }

    The output is a list of dictionaries, each containing the following structure:
    [
        {
            "package": "<library_name>",
            "installed": "<installed_version>",
            "latest": "<latest_version_on_pypi>"
        },
        ...
    ]

    Args:
        dependencies (dict): A dictionary of dependencies, where keys are package names and values are version specifications.

    Returns:
        List of dicts with keys ``package``, ``installed``, ``latest``
        for each outdated package.
    """
    outdated: List[Dict] = []

    for dependency in dependencies:
        dependency_name = dependency.get("name")
        current_version = dependency.get("version")

        latest = get_latest_version(dependency_name)

        if latest and latest != current_version:
            latest_metrics = get_dependency_metrics(dependency_name, latest)
            outdated.append(
                {
                    "name": dependency_name,
                    "installed_version": current_version,
                    "latest_version": latest,
                    "status": "outdated",
                    "latest_age_days": latest_metrics.get("age_days", 0),
                }
            )
        elif latest:
            outdated.append(
                {
                    "name": dependency_name,
                    "installed_version": current_version,
                    "latest_version": latest,
                    "status": "up_to_date",
                }
            )

    return outdated
