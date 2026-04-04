"""
py_pip_man/core/utils.py

Helper functions used by the analysis pipeline.
"""

import os
import zipfile


def extract_zip(zip_path: str, target_dir: str) -> str:
    """
    Extract a ZIP file into a directory.

    Args:
        zip_path:   Path to the .zip file.
        target_dir: Directory where the files will be placed.

    Returns:
        The same target_dir path, so it can be used directly in the next step.

    Raises:
        FileNotFoundError: The zip_path does not exist.
        ValueError:        The file is not a valid ZIP archive.
    """
    if not os.path.exists(zip_path):
        raise FileNotFoundError(f"File not found: {zip_path}")

    if not zipfile.is_zipfile(zip_path):
        raise ValueError(f"Not a valid ZIP file: {zip_path}")

    with zipfile.ZipFile(zip_path, "r") as zip_file:
        zip_file.extractall(target_dir)

    return target_dir


def resolve_project_root(target_dir: str) -> str:
    """
    Return the folder that contains the project files.

    Some ZIP files place everything inside a single folder when extracted:

        my_project-main/
            src/
            requirements.txt
            ...

    When that happens, this function goes into that folder automatically,
    so the pipeline always starts from the right place.

    Args:
        target_dir: Folder created by extract_zip.

    Returns:
        Path to the folder that contains the project files.

    Raises:
        FileNotFoundError: target_dir does not exist.
    """
    if not os.path.isdir(target_dir):
        raise FileNotFoundError(f"Directory not found: {target_dir}")

    entries = os.listdir(target_dir)
    inner_folder = os.path.join(target_dir, entries[0])

    if len(entries) == 1 and os.path.isdir(inner_folder):
        return inner_folder