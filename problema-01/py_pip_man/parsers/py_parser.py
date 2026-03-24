import ast
from typing import Any, Dict, Set, Type, Callable
from networkx import DiGraph
from py_pip_man.core.utils import is_valid_token, PY_KEYWORDS, PY_BUILTINS
from py_pip_man.core.graph_logic import build_ast_graph, walk_ast_graph

def _collect_target_names(target: ast.AST) -> Set[str]:
    """
    Collect variable names bound by an assignment-like target.

    Args:
        target (ast.AST): Target node.

    Returns:
        Set[str]: Names bound by the target.
    """
    names: Set[str] = set()

    if isinstance(target, ast.Name):
        names.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for element in target.elts:
            names.update(_collect_target_names(element))
    elif isinstance(target, ast.Starred):
        names.update(_collect_target_names(target.value))

    return names


def _collect_function_args(arguments: ast.arguments) -> Set[str]:
    """
    Collect parameter names from a function signature.

    Args:
        arguments (ast.arguments): Function arguments node.

    Returns:
        Set[str]: Parameter names.
    """
    names: Set[str] = set()

    for arg in arguments.posonlyargs:
        names.add(arg.arg)
    for arg in arguments.args:
        names.add(arg.arg)
    for arg in arguments.kwonlyargs:
        names.add(arg.arg)

    if arguments.vararg is not None:
        names.add(arguments.vararg.arg)

    if arguments.kwarg is not None:
        names.add(arguments.kwarg.arg)

    return names

def process_node(node: ast.AST, dependency_graph: DiGraph, observations: Dict[str, Any]) -> None:
    handler = DISPATCH.get(type(node))
    if handler:
        handler(node, dependency_graph, observations)

def handle_import(node, graph, obs):
    for alias in node.names:
        module = alias.name.split(".")[0]
        obs["modules"].add(module)
        graph.add_node(module, label="module")

        if alias.asname:
            local_name = alias.asname
            obs["aliases"][local_name] = module
            obs["bindings"][local_name] = (module, "alias")
            graph.add_node(local_name, label="alias")
            graph.add_edge(local_name, module)


def handle_import_from(node, graph, obs):
    if node.module is None:
        return

    module = node.module.split(".")[0]
    obs["modules"].add(module)
    graph.add_node(module, label="module")

    for alias in node.names:
        if alias.name == "*":
            continue

        local_name = alias.asname or alias.name
        obs["bindings"][local_name] = (module, "imported_item")
        obs["imported_items"].add(local_name)
        graph.add_node(local_name, label="imported_item")
        graph.add_edge(local_name, module)


def handle_function(node, graph, obs):
    obs["functions"].add(node.name)
    graph.add_node(node.name, label="function")

    for arg_name in _collect_function_args(node.args):
        obs["locals"].add(arg_name)
        if is_valid_token(arg_name) and not graph.has_node(arg_name):
            graph.add_node(arg_name, label="param")


def handle_class(node, graph, obs):
    obs["classes"].add(node.name)
    graph.add_node(node.name, label="class")


def handle_assign_like(node, graph, obs):
    targets = getattr(node, "targets", None) or [getattr(node, "target", None)]
    for target in targets:
        obs["locals"].update(_collect_target_names(target))


def handle_for(node, graph, obs):
    obs["locals"].update(_collect_target_names(node.target))


def handle_with(node, graph, obs):
    for item in node.items:
        if item.optional_vars is not None:
            obs["locals"].update(_collect_target_names(item.optional_vars))


def handle_except(node, graph, obs):
    if isinstance(node.name, str) and node.name:
        obs["locals"].add(node.name)


def handle_name(node, graph, obs):
    if isinstance(node.ctx, ast.Load):
        obs["usages"].add(node.id)

DISPATCH: Dict[Type[ast.AST], Callable] = {
    ast.Import: handle_import,
    ast.ImportFrom: handle_import_from,
    ast.FunctionDef: handle_function,
    ast.AsyncFunctionDef: handle_function,
    ast.ClassDef: handle_class,

    ast.Assign: handle_assign_like,
    ast.AnnAssign: handle_assign_like,
    ast.AugAssign: handle_assign_like,
    ast.NamedExpr: handle_assign_like,
    ast.comprehension: handle_assign_like,

    ast.For: handle_for,
    ast.AsyncFor: handle_for,

    ast.With: handle_with,
    ast.ExceptHandler: handle_except,

    ast.Name: handle_name,
}

def extract_tokens(filename: str) -> Dict[str, Any]:
    """
    Parse a Python file and collect observations.

    Builds a NetworkX graph from the AST and traverses it in topological order
    instead of using ``ast.walk``.

    Args:
        filename (str): Path to the Python file.

    Returns:
        Dict[str, Any]: Observations collected from the AST.
    """
    observations: Dict[str, Any] = {
        "modules": set(),
        "bindings": {},       # local name -> (module, kind)
        "imported_items": set(),
        "aliases": {},        # local alias -> module
        "locals": set(),
        "functions": set(),
        "classes": set(),
        "usages": set(),
    }

    with open(filename, "r", encoding="utf-8") as file:
        content = file.read()

    tree = ast.parse(content, filename=filename)

    # Build a NetworkX graph from the AST, then walk it via the graph.
    ast_graph = build_ast_graph(tree)
    dependency_graph = DiGraph()

    for node in walk_ast_graph(ast_graph):
        process_node(node, dependency_graph, observations)

    return observations