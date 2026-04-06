import os
import zipfile

def extract_zip(zip_path: str, target_dir: str) -> str:
    """
    Extracts a ZIP file into a specific directory.

    Args:
        zip_path:   Path to the .zip file.
        target_dir: Directory where the files will be placed.

    Returns:
        The target_dir path for chaining operations.

    Raises:
        FileNotFoundError: If zip_path does not exist.
        ValueError: If the file is not a valid ZIP archive.
    """
    if not os.path.exists(zip_path):
        raise FileNotFoundError(f"File not found: {zip_path}")

    if not zipfile.is_zipfile(zip_path):
        raise ValueError(f"Not a valid ZIP file: {zip_path}")

    # Ensure target directory exists before extraction
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)

    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        zip_ref.extractall(target_dir)

    return target_dir

def resolve_project_root(target_dir: str) -> str:
    """
    Identifies the actual project root directory after extraction.

    Some ZIP files (like GitHub downloads) wrap everything in a single 
    inner folder. This function detects if target_dir contains exactly 
    one directory and enters it automatically.

    Args:
        target_dir: The initial folder created by extract_zip.

    Returns:
        Path to the actual folder containing project files.
    """
    if not os.path.isdir(target_dir):
        return target_dir

    entries = os.listdir(target_dir)
    
    # Check if it's a "wrapped" project (only one entry and it's a directory)
    if len(entries) == 1:
        inner_folder = os.path.join(target_dir, entries[0])
        if os.path.isdir(inner_folder):
            return inner_folder

    # Default case: returns the original target_dir if not wrapped
    return target_dir