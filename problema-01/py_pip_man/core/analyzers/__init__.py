"""
Analyzers package.

Public facade — import the high-level functions from here rather than
reaching into sub-packages directly.
"""

from py_pip_man.core.analyzers.coordinator import (
    analyze_file,
    analyze_project,
)

__all__ = ["analyze_file", "analyze_project"]
