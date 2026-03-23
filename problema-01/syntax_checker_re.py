"""
Analyze Python source code with a networkx dependency graph and detect:
- ghost dependencies: names used but not resolved by imports/definitions
- zombie dependencies: imports that are never used
"""

import networkx as nx
import builtins
import keyword
import os
import re

from typing import Any, Dict, List, Set, Tuple

PY_KEYWORDS: Set[str] = set(keyword.kwlist)
PY_BUILTINS: Set[str] = set(dir(builtins))

# ---------------------------------------------------------------------------
# Compiled patterns dict
# ---------------------------------------------------------------------------

PATTERNS: Dict[str, re.Pattern] = {
    # import mod [as alias]
    "import": re.compile(
        r"^\s*import\s+([\w.]+)(?:\s+as\s+(\w+))?",
        re.MULTILINE,
    ),
    # from mod import name [as alias], name2 [as alias2], ...
    "from_import": re.compile(
        r"^\s*from\s+([\w.]+)\s+import\s+(.+)",
        re.MULTILINE,
    ),
    # def / async def
    "function": re.compile(
        r"^\s*(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)",
        re.MULTILINE,
    ),
    # class Foo
    "class": re.compile(
        r"^\s*class\s+(\w+)",
        re.MULTILINE,
    ),
    # plain assignment  a = …  |  a, b = …  |  a += …
    "assign": re.compile(
        r"^\s*([\w][\w,\s\[\]]*?)\s*(?:\+|-|\*\*?|//?|%|&|\||\^|>>|<<)?=(?!=)",
        re.MULTILINE,
    ),
    # annotated assignment  a: Type  or  a: Type = ...
    "ann_assign": re.compile(
        r"^\s*([\w][\w,\s\[\]]*?)\s*:",
        re.MULTILINE,
    ),
    # for target in …  /  async for target in …
    "for_loop": re.compile(
        r"^\s*(?:async\s+)?for\s+([\w,\s\[\]()]+?)\s+in\b",
        re.MULTILINE,
    ),
    # comprehension targets
    "comp_for": re.compile(
        r"\bfor\s+([\w,\s\[\]()]+?)\s+in\b",
        re.MULTILINE,
    ),
    # with … as target
    "with_stmt": re.compile(
        r"\bas\s+(\w+)\s*(?:,|:)",
        re.MULTILINE,
    ),
    # except ExcType as name:
    "except_handler": re.compile(
        r"^\s*except\s+[^:]+\s+as\s+(\w+)\s*:",
        re.MULTILINE,
    ),
    # walrus  name := …
    "walrus": re.compile(
        r"\b(\w+)\s*:=",
        re.MULTILINE,
    ),
    # every bare identifier
    "usage": re.compile(
        r"(?<!\.)\b([A-Za-z_]\w*)\b"
    ),
}

# Secondary helper: one "name [as alias]" item inside a from-import clause.
_RE_IMPORT_ITEM = re.compile(r"(\w+)(?:\s+as\s+(\w+))?")

# Noise stripper: blanks string literals and comments, preserving newlines.
_RE_NOISE = re.compile(
    r'""".*?"""|'
    r"'''.*?'''|"
    r'"(?:\\.|[^"\\])*"|'
    r"'(?:\\.|[^'\\])*'|"
    r"#[^\n]*",
    re.DOTALL,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def is_valid_token(token: str) -> bool:
    """
    Decide whether a token is meaningful for dependency analysis.

    Args:
        token (str): Candidate identifier.

    Returns:
        bool: True when the token should be considered.
    """
    return (
        bool(token)
        and token not in PY_KEYWORDS
        and token not in PY_BUILTINS
        and len(token) > 1
        and not (token.startswith("__") and token.endswith("__"))
    )


def _strip_noise(source: str) -> str:
    def _blank(m: re.Match) -> str:
        return re.sub(r"[^\n]", " ", m.group(0))

    return _RE_NOISE.sub(_blank, source)


def _extract_names(text: str) -> Set[str]:
    return set(re.findall(r"\b([A-Za-z_]\w*)\b", text))


def _parse_func_args(args_str: str) -> Set[str]:
    names: Set[str] = set()
    for part in args_str.split(","):
        part = re.split(r"[=:]", part)[0].strip().lstrip("*")
        if re.match(r"^\w+$", part):
            names.add(part)
    return names


def _is_kwarg_name(match: re.Match) -> bool:
    """
    Return True when the matched identifier is a keyword-argument name like:
        encoding=...
        data=True
    but not comparison operators like ==, !=, <=, >=, or :=.
    """
    suffix = match.string[match.end():]
    suffix = suffix.lstrip()
    if not suffix.startswith("="):
        return False
    if suffix.startswith(("==", "!=", "<=", ">=", ":=")):
        return False
    return True


# ---------------------------------------------------------------------------
# Token processor
# ---------------------------------------------------------------------------

def process_token(label: str, match: re.Match, observations: Dict[str, Any]) -> None:
    if label == "import":
        module = match.group(1).split(".")[0]
        alias = match.group(2)
        observations["modules"].add(module)
        if alias:
            observations["aliases"][alias] = module
            observations["bindings"][alias] = (module, "alias")

    elif label == "from_import":
        module = match.group(1).split(".")[0]
        items_text = match.group(2).strip().strip("()")
        observations["modules"].add(module)

        for item_m in _RE_IMPORT_ITEM.finditer(items_text):
            name = item_m.group(1)
            alias = item_m.group(2)
            if name == "*":
                continue
            local_name = alias or name
            observations["bindings"][local_name] = (module, "imported_item")
            observations["imported_items"].add(local_name)
            if module == "typing":
                observations["typing_items"].add(local_name)

    elif label == "function":
        func_name = match.group(1)
        args = _parse_func_args(match.group(2))
        observations["functions"].add(func_name)
        observations["locals"].update(args)

    elif label == "class":
        observations["classes"].add(match.group(1))

    elif label in ("assign", "ann_assign", "for_loop", "comp_for", "with_stmt", "except_handler", "walrus"):
        observations["locals"].update(
            n for n in _extract_names(match.group(1)) if is_valid_token(n)
        )

    elif label == "usage":
        token = match.group(1)

        # Skip dotted attributes like ".split", ".DiGraph"
        if match.start() > 0 and match.string[match.start() - 1] == ".":
            return

        # Skip keyword-argument names like "encoding=" or "data=True"
        if _is_kwarg_name(match):
            return

        if is_valid_token(token):
            observations["usages"].add(token)


# ---------------------------------------------------------------------------
# Extraction pipeline
# ---------------------------------------------------------------------------

def extract_tokens(filename: str) -> Dict[str, Any]:
    observations: Dict[str, Any] = {
        "modules": set(),
        "bindings": {},         # local_name -> (module, kind)
        "imported_items": set(),
        "aliases": {},          # local_alias -> module
        "locals": set(),
        "functions": set(),
        "classes": set(),
        "usages": set(),
        "typing_items": set(),
        "dotted_rhs": set(),
    }

    with open(filename, "r", encoding="utf-8") as fh:
        raw_source = fh.read()

    source = _strip_noise(raw_source)

    # Track dotted accesses like os.path, nx.DiGraph
    dotted_pairs = set(re.findall(r"\b(\w+)\.(\w+)\b", source))
    observations["dotted_rhs"] = {right for _, right in dotted_pairs}

    pipeline: nx.DiGraph = nx.DiGraph()

    ordered_labels = [
        "import",
        "from_import",
        "function",
        "class",
        "assign",
        "ann_assign",
        "for_loop",
        "comp_for",
        "with_stmt",
        "except_handler",
        "walrus",
        "usage",
        "observations",
    ]

    for label in ordered_labels:
        pipeline.add_node(label)

    for i in range(len(ordered_labels) - 1):
        pipeline.add_edge(ordered_labels[i], ordered_labels[i + 1])

    for label in ordered_labels:
        if label == "observations":
            continue
        pattern = PATTERNS.get(label)
        if pattern is not None:
            pipeline.nodes[label]["matches"] = list(pattern.finditer(source))

    for label in nx.topological_sort(pipeline):
        if label == "observations":
            continue
        for match in pipeline.nodes[label].get("matches", []):
            process_token(label, match, observations)

    return observations


# ---------------------------------------------------------------------------
# Dependency graph construction
# ---------------------------------------------------------------------------

def build_graph(filename: str, observations: Dict[str, Any]) -> nx.DiGraph:
    """Build a dependency graph from the extracted observations.
    
    Args:
        filename (str): The name of the analyzed file, used for module naming.
        observations (Dict[str, Any]): The collected observations from token extraction.

    Returns:
        nx.DiGraph: A directed graph where nodes represent modules, functions, classes, and other identifiers, and edges represent dependencies between them.
    """
    dependency_graph = nx.DiGraph()
    module_name = os.path.splitext(os.path.basename(filename))[0]

    for module in sorted(observations["modules"]):
        dependency_graph.add_node(module, label="module")

    for local_name, (module, kind) in observations["bindings"].items():
        dependency_graph.add_node(local_name, label=kind)
        dependency_graph.add_edge(local_name, module)

    for name in sorted(observations["functions"]):
        if not dependency_graph.has_node(name):
            dependency_graph.add_node(name, label="function")

    for name in sorted(observations["classes"]):
        if not dependency_graph.has_node(name):
            dependency_graph.add_node(name, label="class")

    for name in sorted(observations["locals"]):
        if name == module_name:
            continue
        if not dependency_graph.has_node(name):
            dependency_graph.add_node(name, label="local")

    internal_names = (
        observations["locals"]
        | observations["functions"]
        | observations["classes"]
        | {module_name}
    )

    for name in sorted(observations["usages"]):
        if name in internal_names:
            continue
        if name in observations["aliases"]:
            if not dependency_graph.has_node(name):
                dependency_graph.add_node(name, label="alias")
            continue
        if name in observations["modules"]:
            if not dependency_graph.has_node(name):
                dependency_graph.add_node(name, label="module")
            continue
        if is_valid_token(name) and not dependency_graph.has_node(name):
            dependency_graph.add_node(name, label="usage")

    return dependency_graph


# ---------------------------------------------------------------------------
# Inconsistency detection
# ---------------------------------------------------------------------------

def find_inconsistences(filename: str, observations: Dict[str, Any]) -> Dict[str, List[str]]:
    module_name = os.path.splitext(os.path.basename(filename))[0]

    resolved_usage: Set[str] = set(observations["usages"])

    # Alias used -> source module counts as used.
    for alias, module in observations["aliases"].items():
        if alias in observations["usages"]:
            resolved_usage.add(module)

    # Any imported item from a module used -> module counts as used.
    module_usage_map: Dict[str, Set[str]] = {}
    for local_name, (module, kind) in observations["bindings"].items():
        module_usage_map.setdefault(module, set()).add(local_name)

    for module, local_names in module_usage_map.items():
        if local_names & observations["usages"]:
            resolved_usage.add(module)

    known_names: Set[str] = (
        observations["modules"]
        | set(observations["bindings"].keys())
        | observations["locals"]
        | observations["functions"]
        | observations["classes"]
        | observations["typing_items"]
        | {module_name}
    )

    dotted_rhs = observations.get("dotted_rhs", set())

    ghost_dependencies: List[str] = sorted(
        name for name in observations["usages"]
        if name not in known_names
        and name not in dotted_rhs
        and is_valid_token(name)
    )

    zombie_dependencies: Set[str] = set()

    exempt_modules = {"builtins", "typing"}
    for module in observations["modules"]:
        if module in exempt_modules:
            continue
        if module not in resolved_usage:
            zombie_dependencies.add(module)

    for local_name, (module, kind) in observations["bindings"].items():
        if kind == "alias" and local_name not in observations["usages"]:
            zombie_dependencies.add(module)
        elif kind == "imported_item" and local_name not in observations["usages"]:
            zombie_dependencies.add(local_name)

    return {
        "ghost_dependencies": ghost_dependencies,
        "zombie_dependencies": sorted(zombie_dependencies),
    }


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def sintax_check(filename: str) -> Tuple[nx.DiGraph, Dict[str, List[str]]]:
    observations = extract_tokens(filename)
    dependency_graph = build_graph(filename, observations)
    result = find_inconsistences(filename, observations)
    return dependency_graph, result


if __name__ == "__main__":
    filename = "syntax_checker_re.py"
    dependency_graph, result = sintax_check(filename)

    print("result:", result)
    print("nodes:", list(dependency_graph.nodes(data=True)))
    print("edges:", list(dependency_graph.edges()))