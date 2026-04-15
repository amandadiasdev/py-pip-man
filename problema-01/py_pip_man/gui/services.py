from py_pip_man.gui.constants import DEPENDENCY_TYPES


def get_items(result, key):
    """
    Returns a list of items from a given category of the analysis result.

    Handles different return formats from the coordinator:
    - Dicts in the format: {"key": {"items": [...]}}
    - Direct lists: {"key": [...]}
    - Key variations with "_" or "-"

    Parameters:
        result (dict): Dictionary returned by the coordinator.
        key (str): Name of the category to extract.

    Returns:
        list: List of items from the category, or empty list if not found.
    """
    block = result.get(key)

    if block is None:
        if "_" in key:
            block = result.get(key.replace("_", "-"))
        elif "-" in key:
            block = result.get(key.replace("-", "_"))

    if isinstance(block, dict):
        items = block.get("items", [])
        if isinstance(items, list):
            return items

    if isinstance(block, list):
        return block

    return []


def extract_item_name(item):
    """Extracts the name from an item regardless of its format."""
    if isinstance(item, dict):
        return item.get("name", item.get("name", "-"))
    return str(item)


def build_table_rows(result: dict) -> list:
    """
    Builds the list of rows to be displayed in the interface table.

    Each row contains the dependency name and its status
    (declared, ghost, zombie, missing, unused).

    Parameters:
        result (dict): Result returned by the analysis.

    Returns:
        list: List of dicts in the format:
              {"name": str, "status": str}
    """
    rows = []

    for key, status, _ in DEPENDENCY_TYPES:
        for item in get_items(result, key):
            rows.append(
                {
                    "name": extract_item_name(item),
                    "status": status,
                    "size_kb": item.get("size_kb", 0.0),
                    "age_days": item.get("age_days", 0),
                }
            )

    rows.sort(key=lambda item: (item["status"], item["name"]))
    return rows


def calculate_counters(result: dict) -> dict:
    """
    Calculates dependency metrics for display in the interface cards.

    Parameters:
        result (dict): Analysis result.

    Returns:
        dict: Dictionary with the count of each dependency type:
              {
                  "declared": int,
                  "ghost": int,
                  "zombie": int,
                  "missing": int,
                  "unused": int
              }
    """
    counters = {}

    for key, status, _ in DEPENDENCY_TYPES:
        counters[status] = len(get_items(result, key))

    all_names = set()
    for key, _, _ in DEPENDENCY_TYPES:
        for item in get_items(result, key):
            all_names.add(extract_item_name(item))
    counters["all"] = len(all_names)

    return counters


def filter_rows(rows: list, active_filter: str) -> list:
    """
    Filters table rows based on the selected filter.

    Returns all rows if the "all" filter is active, otherwise returns
    only the rows that match the selected status.
    """
    if active_filter == "all":
        return rows
    return [row for row in rows if row["status"] == active_filter]
