#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read-only AST checker for FastBrace layer style and import boundaries.

Usage:
    python scripts/check_layer_style.py [path ...]
"""

import argparse
import ast
import io
import re
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head", "api_route"}
PATH_PARAM_PATTERN = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)(?::[^}]*)?\}")

# Cross-layer import boundary constants
DOMAIN_FORBIDDEN_ROOTS = {"api", "application", "entrance", "event_handlers"}
DOMAIN_PURE_FORBIDDEN_ROOTS = {"sqlalchemy"}
DOMAIN_PURE_FORBIDDEN_PREFIXES = ("infrastructure.models",)
APP_FORBIDDEN_ROOTS = {"api", "entrance", "event_handlers"}
INFRA_FORBIDDEN_ROOTS = {"api", "application", "entrance", "event_handlers"}
INFRA_API_ALLOWED_FILES = {Path("infrastructure/core/routers.py")}


def _extract_route_paths(node: ast.FunctionDef | ast.AsyncFunctionDef, routers: set[str]) -> list[str]:
    """Extract route path templates from router decorators."""
    paths: list[str] = []
    for item in node.decorator_list:
        if (
            isinstance(item, ast.Call)
            and isinstance(item.func, ast.Attribute)
            and isinstance(item.func.value, ast.Name)
            and item.func.value.id in routers
            and item.func.attr in HTTP_METHODS
        ):
            if item.args and isinstance(item.args[0], ast.Constant) and isinstance(item.args[0].value, str):
                paths.append(item.args[0].value)
            else:
                for kw in item.keywords:
                    if (
                        kw.arg == "path"
                        and isinstance(kw.value, ast.Constant)
                        and isinstance(kw.value.value, str)
                    ):
                        paths.append(kw.value.value)
    return paths


def _is_health_probe_route(route_paths: list[str]) -> bool:
    """Return whether all route paths belong to health probes."""
    return bool(route_paths) and all(
        path == "/health" or path.startswith("/health/") for path in route_paths
    )


def check_layer_imports(source: str, relative_path: Path) -> list[tuple[int, str, str]]:
    """Check DDD cross-layer import direction rules (FB010-FB012)."""
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return [(error.lineno or 1, "FB000", error.msg)]

    parts = relative_path.parts
    if not parts:
        return []
    layer = parts[0]
    issues: list[tuple[int, str, str]] = []

    imported_modules: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.append((node.lineno, alias.name))
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            imported_modules.append((node.lineno, node.module))

    is_domain_repo_impl = relative_path.parent == Path("domain/repo")

    for lineno, module in imported_modules:
        top = module.split(".")[0]

        if layer == "domain" and (
            top in DOMAIN_FORBIDDEN_ROOTS
            or (
                not is_domain_repo_impl
                and (
                    top in DOMAIN_PURE_FORBIDDEN_ROOTS
                    or any(
                        module == prefix or module.startswith(f"{prefix}.")
                        for prefix in DOMAIN_PURE_FORBIDDEN_PREFIXES
                    )
                )
            )
        ):
            issues.append(
                (
                    lineno,
                    "FB010",
                    f"Domain layer must not import {module}",
                )
            )
        elif layer == "application" and top in APP_FORBIDDEN_ROOTS:
            issues.append(
                (
                    lineno,
                    "FB011",
                    f"Application layer must not import {module}",
                )
            )
        elif layer == "infrastructure" and top in INFRA_FORBIDDEN_ROOTS:
            if relative_path in INFRA_API_ALLOWED_FILES and top == "api":
                continue
            issues.append(
                (
                    lineno,
                    "FB012",
                    f"Infrastructure layer must not import {module}",
                )
            )

    return issues


def check_source(
    source: str,
    *,
    route_file: bool = True,
    relative_path: Path | None = None,
) -> list[tuple[int, str, str]]:
    """Return (line, code, message) tuples via static AST inspection without importing target code."""
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return [(error.lineno or 1, "FB000", error.msg)]
    issues: list[tuple[int, str, str]] = []
    lines = source.splitlines()
    imports: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                imports[alias.asname or alias.name] = f"{node.module}.{alias.name}"
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports[alias.asname or alias.name] = alias.name

    def qualified(node):
        if isinstance(node, ast.Name):
            return imports.get(node.id, node.id)
        if isinstance(node, ast.Attribute):
            return f"{qualified(node.value)}.{node.attr}"
        return ""

    def is_depends(node):
        return isinstance(node, ast.Call) and qualified(node.func) in {
            "fastapi.Depends",
            "fastapi.params.Depends",
        }

    def dependency(argument, default):
        if is_depends(default):
            return True
        annotation = argument.annotation
        return (
            isinstance(annotation, ast.Subscript)
            and qualified(annotation.value) in {"typing.Annotated", "typing_extensions.Annotated"}
            and isinstance(annotation.slice, ast.Tuple)
            and any(is_depends(item) for item in annotation.slice.elts[1:])
        )

    def report(node, code, message):
        issues.append((node.lineno, code, message))

    if relative_path is not None:
        issues.extend(check_layer_imports(source, relative_path))

    if not route_file:
        for cls in (node for node in tree.body if isinstance(node, ast.ClassDef)):
            if not ast.get_docstring(cls):
                report(cls, "FB006", "Missing interface class docstring")
            for node in cls.body:
                if (
                    isinstance(node, FUNCTIONS)
                    and not node.name.startswith("_")
                    and not ast.get_docstring(node)
                ):
                    report(
                        node,
                        "FB006",
                        "Missing public method docstring",
                    )
        return issues

    routers = {
        target.id
        for node in tree.body
        if isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Call)
        and qualified(node.value.func) == "fastapi.APIRouter"
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    routes = [
        node
        for node in tree.body
        if isinstance(node, FUNCTIONS)
        and any(
            isinstance(item, ast.Call)
            and isinstance(item.func, ast.Attribute)
            and isinstance(item.func.value, ast.Name)
            and item.func.value.id in routers
            and item.func.attr in HTTP_METHODS
            for item in node.decorator_list
        )
    ]
    comments = [
        token
        for token in tokenize.generate_tokens(io.StringIO(source).readline)
        if token.type == tokenize.COMMENT
    ]
    for node in routes:
        route_paths = _extract_route_paths(node, routers)
        path_params = {
            match
            for route_path in route_paths
            for match in PATH_PARAM_PATTERN.findall(route_path)
        }
        is_health_probe = _is_health_probe_route(route_paths)

        if not ast.get_docstring(node):
            report(node, "FB003", "Route missing docstring")
        positional = node.args.posonlyargs + node.args.args
        defaults = [None] * (len(positional) - len(node.args.defaults)) + node.args.defaults
        for argument, default in zip(
            positional + node.args.kwonlyargs,
            defaults + node.args.kw_defaults,
            strict=True,
        ):
            if (
                argument.arg != "request"
                and argument.arg not in path_params
                and not dependency(argument, default)
            ):
                report(
                    argument,
                    "FB001",
                    "Business parameters must be named request or match a path param; other parameters must use Depends",
                )
        if node.args.vararg or node.args.kwarg:
            report(node, "FB001", "Variadic arguments are forbidden in routes")

        if not is_health_probe:
            returns = [item for item in ast.walk(node) if isinstance(item, ast.Return)]
            if not returns:
                report(node, "FB002", "Route missing unified JSONResponse return")
            for item in returns:
                value = item.value
                valid = (
                    isinstance(value, ast.Call)
                    and qualified(value.func)
                    in {"starlette.responses.JSONResponse", "fastapi.responses.JSONResponse"}
                    and not value.args
                    and len(value.keywords) == 2
                )
                keywords = {kw.arg: kw.value for kw in value.keywords} if valid else {}
                status = qualified(keywords.get("status_code"))
                content = keywords.get("content")
                if not (
                    valid
                    and status in {"starlette.status.HTTP_200_OK", "fastapi.status.HTTP_200_OK"}
                    and isinstance(content, ast.Name)
                    and content.id == "result"
                ):
                    report(
                        item,
                        "FB002",
                        "Return value must be JSONResponse(status_code=HTTP_200_OK, content=result)",
                    )

        for token in comments:
            if node.lineno <= token.start[0] <= (node.end_lineno or node.lineno):
                issues.append(
                    (
                        token.start[0],
                        "FB004",
                        "Use docstrings instead of comments inside routes",
                    )
                )
        for previous, current in zip(node.body, node.body[1:], strict=False):
            gap = lines[previous.end_lineno : current.lineno - 1]
            if gap != [""]:
                report(
                    current,
                    "FB005",
                    "Keep exactly one blank line between top-level statements in routes (including after docstring)",
                )
        index = tree.body.index(node)
        if index:
            previous = tree.body[index - 1]
            if isinstance(previous, FUNCTIONS):
                start = min(item.lineno for item in node.decorator_list)
                if lines[previous.end_lineno : start - 1] != ["", ""]:
                    report(
                        node,
                        "FB005",
                        "Keep exactly two blank lines between top-level route functions (including decorators)",
                    )
    return issues


def main() -> int:
    """CLI entrypoint for layer style and cross-layer import checks."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="Defaults to all layers, API routes, and domain interfaces",
    )
    args = parser.parse_args()
    paths = args.paths or [
        ROOT / "api",
        ROOT / "application",
        ROOT / "domain",
        ROOT / "entrance",
        ROOT / "event_handlers",
        ROOT / "infrastructure",
    ]
    files = sorted(
        {
            file.resolve()
            for path in paths
            for file in (path.rglob("*.py") if path.is_dir() else [path])
        }
    )
    count = 0
    for path in files:
        relative = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
        is_route = relative.parent == Path("api")
        is_interface = relative.parent in {
            Path("domain/repo/interfaces"),
            Path("domain/service/interfaces"),
        }
        source = path.read_text(encoding="utf-8")
        if is_route or is_interface:
            issues = check_source(source, route_file=is_route, relative_path=relative)
        else:
            issues = check_layer_imports(source, relative)
        for line, code, message in issues:
            print(f"{relative}:{line}: {code} {message}")
            count += 1
    print(f"Layer style check: {count} issue(s)")
    return int(count > 0)


if __name__ == "__main__":
    raise SystemExit(main())
