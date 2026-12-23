#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : container.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Lightweight IoC dependency injection container
"""

import threading
from typing import Any

from infrastructure.core.enum_var import BeanScope
from infrastructure.core.error_handler import GlobalException


class BeanDefinition:
    """Metadata for a registered bean."""

    def __init__(self, bean_class: type, scope: str = BeanScope.SINGLETON.value):
        self.bean_class = bean_class
        self.scope = scope


class Container:
    """Lightweight dependency injection container.

    Supported scopes:
    - SINGLETON: Shared singleton instance across requests
    - PROTOTYPE: New instance per lookup
    """

    def __init__(self) -> None:
        self._bean_definitions: dict[str, BeanDefinition] = {}
        self._singleton_instances: dict[str, Any] = {}
        self._lock = threading.Lock()

    def register(self, name: str, bean_class: type, scope: str = BeanScope.PROTOTYPE.value):
        """Register a bean definition."""
        if name in self._bean_definitions:
            raise GlobalException(f"Bean '{name}' 已注册")
        self._bean_definitions[name] = BeanDefinition(bean_class, scope)

    def injectable(self, name: str, scope: str = BeanScope.SINGLETON.value):
        """Class decorator to register a bean."""
        def decorator(cls: type):
            self.register(name, cls, scope)
            return cls

        return decorator

    def autowire(self, name: str, scope: str = BeanScope.SINGLETON.value):
        """Decorator alias for injectable."""
        return self.injectable(name=name, scope=scope)

    def get_bean(self, name: str, **kwargs) -> Any:
        """Resolve and return a bean instance."""
        if name not in self._bean_definitions:
            raise GlobalException(f"Bean '{name}' 未注册")

        definition = self._bean_definitions[name]

        if definition.scope == BeanScope.SINGLETON.value:
            if name not in self._singleton_instances:
                with self._lock:
                    if name not in self._singleton_instances:
                        self._singleton_instances[name] = definition.bean_class(**kwargs)
            return self._singleton_instances[name]

        if definition.scope == BeanScope.PROTOTYPE.value:
            return definition.bean_class(**kwargs)

        raise GlobalException(f"不支持的作用域: {definition.scope}")


# Alias and global container instances
BeanFactory = Container

application_factory = Container()
domain_service_factory = Container()
repository_factory = Container()
