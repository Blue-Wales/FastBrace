#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""只读检查 FastBrace 的确定性分层风格；用法：python scripts/check_layer_style.py [路径 ...]。"""

import argparse
import ast
import io
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head", "api_route"}


def check_source(source: str, *, route_file: bool = True) -> list[tuple[int, str, str]]:
    """返回行号、规则编号及说明，不导入目标代码或执行应用。"""
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return [(error.lineno or 1, "FB000", error.msg)]
    issues = []
    lines = source.splitlines()
    imports = {}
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
            "fastapi.Depends", "fastapi.params.Depends"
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

    if not route_file:
        for cls in (node for node in tree.body if isinstance(node, ast.ClassDef)):
            if not ast.get_docstring(cls):
                report(cls, "FB006", "接口类缺少职责 docstring")
            for node in cls.body:
                if isinstance(node, FUNCTIONS) and not node.name.startswith("_") and not ast.get_docstring(node):
                    report(node, "FB006", "公开接口方法缺少契约 docstring")
        return issues

    routers = {
        target.id
        for node in tree.body
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
        and qualified(node.value.func) == "fastapi.APIRouter"
        for target in node.targets if isinstance(target, ast.Name)
    }
    routes = [
        node for node in tree.body if isinstance(node, FUNCTIONS)
        and any(
            isinstance(item, ast.Call) and isinstance(item.func, ast.Attribute)
            and isinstance(item.func.value, ast.Name) and item.func.value.id in routers
            and item.func.attr in HTTP_METHODS for item in node.decorator_list
        )
    ]
    comments = [token for token in tokenize.generate_tokens(io.StringIO(source).readline)
                if token.type == tokenize.COMMENT]
    for node in routes:
        if not ast.get_docstring(node):
            report(node, "FB003", "路由函数缺少简短 docstring")
        positional = node.args.posonlyargs + node.args.args
        defaults = [None] * (len(positional) - len(node.args.defaults)) + node.args.defaults
        for argument, default in zip(positional + node.args.kwonlyargs, defaults + node.args.kw_defaults, strict=True):
            if argument.arg != "request" and not dependency(argument, default):
                report(argument, "FB001", "业务参数统一为 request；其他参数必须通过 Depends 注入")
        if node.args.vararg or node.args.kwarg:
            report(node, "FB001", "路由不得使用可变参数")
        returns = [item for item in ast.walk(node) if isinstance(item, ast.Return)]
        if not returns:
            report(node, "FB002", "路由缺少统一 JSONResponse 返回")
        for item in returns:
            value = item.value
            valid = isinstance(value, ast.Call) and qualified(value.func) in {
                "starlette.responses.JSONResponse", "fastapi.responses.JSONResponse"
            } and not value.args and len(value.keywords) == 2
            keywords = {kw.arg: kw.value for kw in value.keywords} if valid else {}
            status = qualified(keywords.get("status_code"))
            content = keywords.get("content")
            if not (valid and status in {"starlette.status.HTTP_200_OK", "fastapi.status.HTTP_200_OK"}
                    and isinstance(content, ast.Name) and content.id == "result"):
                report(item, "FB002", "返回须为 JSONResponse(status_code=HTTP_200_OK, content=result)")
        for token in comments:
            if node.lineno <= token.start[0] <= (node.end_lineno or node.lineno):
                issues.append((token.start[0], "FB004", "路由函数内使用 docstring，不添加注释"))
        for previous, current in zip(node.body, node.body[1:], strict=False):
            gap = lines[previous.end_lineno:current.lineno - 1]
            if gap != [""]:
                report(current, "FB005", "路由同级完整语句之间恰好空一行（含 docstring 之后）")
        index = tree.body.index(node)
        if index:
            previous = tree.body[index - 1]
            if isinstance(previous, FUNCTIONS):
                start = min(item.lineno for item in node.decorator_list)
                if lines[previous.end_lineno:start - 1] != ["", ""]:
                    report(node, "FB005", "顶层接口函数之间恰好空两行（装饰器计入函数）")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, help="默认检查 API 路由和领域接口")
    args = parser.parse_args()
    paths = args.paths or [ROOT / "api", ROOT / "domain/repo/interfaces", ROOT / "domain/service/interfaces"]
    files = sorted({file.resolve() for path in paths for file in (path.rglob("*.py") if path.is_dir() else [path])})
    count = 0
    for path in files:
        relative = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
        is_route = relative.parent == Path("api")
        is_interface = relative.parent in {Path("domain/repo/interfaces"), Path("domain/service/interfaces")}
        if not (is_route or is_interface):
            continue
        for line, code, message in check_source(path.read_text(encoding="utf-8"), route_file=is_route):
            print(f"{relative}:{line}: {code} {message}")
            count += 1
    print(f"分层风格检查：{count} 个问题")
    return int(count > 0)


if __name__ == "__main__":
    raise SystemExit(main())
