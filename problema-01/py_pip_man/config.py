"""
Global configuration constants.
"""

DEFAULT_IGNORED_DIRS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "build",
    "dist",
    ".mypy_cache",
    ".pytest_cache",
    ".idea",
    ".vscode",
    "node_modules",
    "conftest.py",
}

DEFAULT_IGNORED_FILES = {
    ".DS_Store",
}

SUPPORTED_PY_EXTENSIONS = {".py"}

SUPPORTED_REQ_FILES = {"requirements.txt", "pyproject.toml"}

LOCK_FILE_EXTENSION = ".lock"

PACKAGE_IMPORT_ALIASES = {
    "pillow": "pil",
    "opencv_python": "cv2",
    "pyyaml": "yaml",
    "beautifulsoup4": "bs4",
    "scikit_learn": "sklearn",
    "python_dateutil": "dateutil",
}
