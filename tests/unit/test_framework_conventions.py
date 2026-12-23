#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : test_framework_conventions.py
@Author  : Blue-Wales
@Date    : 2026/07/29 00:00
@Desc    : Scaffold directory structure and branding convention tests
"""

import ast
import io
import re
import tokenize
from pathlib import Path

import yaml

from domain.repo.interfaces.user import IUserRepository
from domain.repo.user_repo import UserRepository
from domain.service.interfaces.permission import IPermissionService
from domain.service.permission_service import PermissionService

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INTERFACE_DIRS = (
    PROJECT_ROOT / "domain" / "repo" / "interfaces",
    PROJECT_ROOT / "domain" / "service" / "interfaces",
)


def test_domain_interfaces_are_separate_from_implementations():
    assert IUserRepository.__module__ == "domain.repo.interfaces.user"
    assert UserRepository.__module__ == "domain.repo.user_repo"
    assert IPermissionService.__module__ == "domain.service.interfaces.permission"
    assert PermissionService.__module__ == "domain.service.permission_service"


def test_domain_interface_contracts_have_docstrings():
    """Domain interfaces must define module, class, and public method contract docstrings."""
    for interface_dir in INTERFACE_DIRS:
        for interface_path in interface_dir.glob("*.py"):
            module = ast.parse(interface_path.read_text(encoding="utf-8"))
            assert ast.get_docstring(module), f"{interface_path} 缺少模块说明"

            for class_node in (node for node in module.body if isinstance(node, ast.ClassDef)):
                assert ast.get_docstring(class_node), (
                    f"{interface_path}:{class_node.name} 缺少接口说明"
                )
                public_methods = (
                    node
                    for node in class_node.body
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and not node.name.startswith("_")
                )
                for method_node in public_methods:
                    assert ast.get_docstring(method_node), (
                        f"{interface_path}:{class_node.name}.{method_node.name} 缺少契约说明"
                    )


def test_deployment_files_are_centralized():
    deploy_dir = PROJECT_ROOT / "deploy"

    assert (deploy_dir / "Dockerfile").is_file()
    assert (deploy_dir / "Dockerfile.dockerignore").is_file()
    assert (deploy_dir / "docker-compose.yml").is_file()
    assert (deploy_dir / "deploy.sh").is_file()
    assert not (PROJECT_ROOT / "docker-compose.yml").exists()
    assert not (PROJECT_ROOT / "scripts" / "Dockerfile").exists()


def test_development_settings_use_FastBrace_brand():
    """Verify development settings retain FastBrace branding."""
    settings_path = PROJECT_ROOT / "infrastructure" / "config" / "settings.dev.yaml"
    settings = yaml.safe_load(settings_path.read_text(encoding="utf-8"))

    assert settings["service_name"] == "FastBrace"
    assert settings["email"]["sender_name"] == "FastBrace"
    assert settings["event_bus"]["name"] == "FastBrace"


def test_agent_skills_mirror_is_synced():
    """Ensure skills/ and .agents/skills/ mirrors stay in sync."""
    skills_dir = PROJECT_ROOT / "skills"
    mirror_dir = PROJECT_ROOT / ".agents" / "skills"

    skill_files = {
        path.relative_to(skills_dir): path.read_text(encoding="utf-8")
        for path in sorted(skills_dir.rglob("*.md"))
    }
    mirror_files = {
        path.relative_to(mirror_dir): path.read_text(encoding="utf-8")
        for path in sorted(mirror_dir.rglob("*.md"))
    }

    assert skill_files == mirror_files


def test_python_comments_and_docstrings_are_english_only():
    """Ensure all Python comments and docstrings across the codebase contain no Chinese characters."""
    cjk_pattern = re.compile(r"[\u4e00-\u9fff]")
    target_roots = (
        PROJECT_ROOT / "api",
        PROJECT_ROOT / "application",
        PROJECT_ROOT / "domain",
        PROJECT_ROOT / "entrance",
        PROJECT_ROOT / "event_handlers",
        PROJECT_ROOT / "infrastructure",
        PROJECT_ROOT / "scripts",
        PROJECT_ROOT / "tests",
        PROJECT_ROOT / "main.py",
    )
    py_files = sorted(
        {
            file.resolve()
            for root in target_roots
            for file in (root.rglob("*.py") if root.is_dir() else [root])
        }
    )

    violations: list[str] = []
    for path in py_files:
        relative = path.relative_to(PROJECT_ROOT)
        source = path.read_text(encoding="utf-8")

        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT and cjk_pattern.search(token.string):
                violations.append(f"{relative}:{token.start[0]}: comment contains Chinese")

        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(
                node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
            ):
                doc = ast.get_docstring(node, clean=False)
                if doc and cjk_pattern.search(doc):
                    lineno = getattr(node, "lineno", 1)
                    violations.append(f"{relative}:{lineno}: docstring contains Chinese")

    assert not violations, "Chinese text found in comments/docstrings:\n" + "\n".join(violations)
