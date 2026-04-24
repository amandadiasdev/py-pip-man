from py_pip_man.gui.constants import DEPENDENCY_TYPES


def get_items(result, key):
    block = result.get(key)

    if block is None:
        if "_" in key:
            block = result.get(key.replace("_", "-"))
        elif "-" in key:
            block = result.get(key.replace("-", "_"))

    if isinstance(block, dict):
        items = block.get("items", [])
        if not isinstance(items, list):
            items = []
    elif isinstance(block, list):
        items = block
    else:
        items = []

    if key == "outdated_dependencies":
        items = [
            item
            for item in items
            if isinstance(item, dict) and item.get("status") == "outdated"
        ]

    return items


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
                    "age_hours": item.get("age_hours", 0),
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
