#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : template_render.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

import os
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from loguru import logger


def find_project_root(marker_files: list[str] | None = None) -> Path:
    """Locate the project root directory using marker files.

    :param marker_files: List of filenames used to identify the project root
    :return: Path object pointing to the project root directory
    """
    if marker_files is None:
        # Common project root marker files
        marker_files = [
            "main.py",  # Entrypoint file
            "pyproject.toml",  # Python project config
            "requirements.txt",  # Dependencies file
            "README.md",  # Documentation file
        ]

    # Walk upwards starting from the current file's directory
    current_path = Path(__file__).resolve().parent

    while current_path != current_path.parent:  # Stop at filesystem root
        # Check whether any marker file exists
        for marker in marker_files:
            marker_path = current_path / marker
            if marker_path.exists():
                logger.debug(f"找到项目根目录: {current_path} (基于标识文件: {marker})")
                return current_path

        # Move up to the parent directory
        current_path = current_path.parent

    # Raise if no project root was found
    raise FileNotFoundError(
        f"找不到项目根目录！请确保项目根目录包含以下任一文件: {', '.join(marker_files)}"
    )


def get_templates_dir_path(
    template_subdir: str = "templates", fallback_to_relative: bool = True
) -> Path:
    """Resolve the templates directory path using multiple strategies.

    :param template_subdir: Name of the templates subdirectory
    :param fallback_to_relative: Whether to fall back to cwd if project root is not found
    :return: Resolved absolute path to the templates directory
    """
    # Strategy 1: Explicit TEMPLATES_DIR environment variable
    env_templates_dir = os.getenv("TEMPLATES_DIR")
    if env_templates_dir:
        templates_path = Path(env_templates_dir)
        if templates_path.exists():
            logger.debug(f"使用环境变量指定的模板目录: {templates_path}")
            return templates_path.resolve()
        logger.warning(f"环境变量TEMPLATES_DIR指定的目录不存在: {env_templates_dir}")

    # Strategy 2: Project root + template_subdir
    try:
        project_root = find_project_root()
        templates_path = project_root / template_subdir

        logger.debug(f"使用项目根目录下的模板目录: {templates_path}")
        return templates_path.resolve()

    except FileNotFoundError as e:
        logger.warning(f"无法找到项目根目录: {e}")

        if not fallback_to_relative:
            raise

    # Strategy 3: Fall back to current working directory + template_subdir
    cwd_templates = Path.cwd() / template_subdir

    logger.warning(f"回退到当前工作目录下的模板目录: {cwd_templates}")
    return cwd_templates.resolve()


class TemplateRender:
    """Jinja2 template manager with reliable template directory resolution."""

    def __init__(self, topic: str, template_dir: str | Path | None = None):
        """Initialize the template manager.

        :param topic: Template topic subdirectory
        :param template_dir: Templates root directory:
            - None: auto-discover under the project root
            - str/Path: explicit templates root directory
        """
        if template_dir is None:
            # Auto-discover templates directory under the project root
            self.template_dir = get_templates_dir_path()
        else:
            # Use the explicitly provided directory
            self.template_dir = Path(template_dir).resolve()

        self.template_dir = self.template_dir / topic

        # Defer directory creation until first use to avoid permission errors for non-root containers
        self._env: Environment | None = None

        logger.debug(f"模板管理器初始化完成，模板目录: {self.template_dir}")

    def _ensure_dir_and_env(self) -> None:
        """Ensure the template directory exists and lazily initialize the Jinja2 environment."""
        if self._env is not None:
            return
        if not self.template_dir.exists():
            self.template_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"创建模板目录: {self.template_dir}")
        self._env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
            autoescape=False,
        )

    @property
    def env(self) -> Environment:
        self._ensure_dir_and_env()
        return self._env

    def render_template(self, template_name: str, **context) -> str:
        """Render a template with the given context variables.

        :param template_name: Template filename (e.g. 'welcome.txt', 'reset_password.html')
        :param context: Template context variables
        :return: Rendered template content
        """
        template = self.env.get_template(template_name)
        content = template.render(**context)
        logger.debug(f"模板渲染成功: {template_name}")
        return content

    def get_template_list(self) -> list[str]:
        """Return a sorted list of all available template filenames."""
        templates = []
        if self.template_dir.exists():
            # Support multiple template file extensions
            for pattern in ["*.txt", "*.html", "*.xml", "*.json"]:
                for file in self.template_dir.glob(pattern):
                    templates.append(file.name)
        return sorted(templates)

    def template_exists(self, template_name: str) -> bool:
        """Check whether a template file exists."""
        template_path = self.template_dir / template_name
        return template_path.exists()

    def create_template_from_string(self, template_name: str, content: str) -> None:
        """Create or overwrite a template file from a string."""
        template_path = self.template_dir / template_name
        template_path.write_text(content, encoding="utf-8")
        logger.info(f"模板文件已创建: {template_path}")

    def get_template_path(self, template_name: str) -> Path:
        """Return the full path to a template file."""
        return self.template_dir / template_name

    def reload_templates(self) -> None:
        """Reload templates by clearing the cached Jinja2 environment."""
        # Reset lazy environment so it re-initializes on next access
        self._env = None
        logger.info("模板缓存已清除，重新加载")
