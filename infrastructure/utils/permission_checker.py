#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : permission_checker.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

from abc import ABC, abstractmethod

from loguru import logger

from infrastructure.core.enum_var import PermissionLevel, Permissions


class PermissionExpression(ABC):
    """Abstract base class for permission expressions."""

    @abstractmethod
    def evaluate(self, user_permissions: dict[str, list[int]]) -> bool:
        """Evaluate the permission expression."""
        pass

    @abstractmethod
    def __str__(self) -> str:
        """Return string representation."""
        pass

    def __and__(self, other: "PermissionExpression") -> "AndExpression":
        """Logical AND operator."""
        return AndExpression(self, other)

    def __or__(self, other: "PermissionExpression") -> "OrExpression":
        """Logical OR operator."""
        return OrExpression(self, other)


class Permission(PermissionExpression):
    """Single permission requirement."""

    def __init__(self, module_name: Permissions, level: PermissionLevel):
        """Initialize a permission requirement.

        :param module_name: Module name
        :param level: Permission level (1: view, 2: edit, 3: export)
        """
        self.module_name = module_name.value
        self.level = level.value

        # Validate permission level
        if self.level not in [1, 2, 3]:
            raise ValueError(f"无效的权限级别: {level}, 必须是1、2或3")

    def evaluate(self, user_permissions: dict[str, list[int]]) -> bool:
        """Evaluate whether the user has this permission.

        :param user_permissions: User permissions dict in the format {"module_name": [levels]}
        :return: True if permitted, False otherwise
        """
        if self.module_name not in user_permissions:
            return False

        return self.level in user_permissions[self.module_name]

    def __str__(self) -> str:
        """Return string representation."""
        level_names = {1: "查看", 2: "编辑", 3: "导出"}
        level_name = level_names.get(self.level, f"级别{self.level}")
        return f"Permission({self.module_name}, {level_name})"

    def __repr__(self) -> str:
        return self.__str__()


class AndExpression(PermissionExpression):
    """Logical AND permission expression."""

    def __init__(self, left: PermissionExpression, right: PermissionExpression):
        self.left = left
        self.right = right

    def evaluate(self, user_permissions: dict[str, list[int]]) -> bool:
        """Return True only if both expressions evaluate to True."""
        return self.left.evaluate(user_permissions) and self.right.evaluate(user_permissions)

    def __str__(self) -> str:
        return f"({self.left} & {self.right})"


class OrExpression(PermissionExpression):
    """Logical OR permission expression."""

    def __init__(self, left: PermissionExpression, right: PermissionExpression):
        self.left = left
        self.right = right

    def evaluate(self, user_permissions: dict[str, list[int]]) -> bool:
        """Return True if either expression evaluates to True."""
        return self.left.evaluate(user_permissions) or self.right.evaluate(user_permissions)

    def __str__(self) -> str:
        return f"({self.left} | {self.right})"


class PermissionChecker:
    """Permission expression evaluator."""

    @staticmethod
    def check(expression: PermissionExpression, user_permissions: dict[str, list[int]]) -> bool:
        """Evaluate a permission expression against user permissions.

        :param expression: Permission expression
        :param user_permissions: User permissions dictionary
        :return: True if permitted, False otherwise
        """
        try:
            result = expression.evaluate(user_permissions)
            logger.info(f"权限检查: {expression} -> {result}")
            return result
        except Exception as e:
            logger.error(f"权限检查出错: {expression}, 错误: {e}")
            return False

    @staticmethod
    def get_required_permissions(expression: PermissionExpression) -> set[str]:
        """Collect all module names referenced in the expression.

        :param expression: Permission expression
        :return: Set of module names
        """
        def _extract_modules(expr: PermissionExpression) -> set[str]:
            if isinstance(expr, Permission):
                return {expr.module_name}
            if isinstance(expr, (AndExpression, OrExpression)):
                return _extract_modules(expr.left) | _extract_modules(expr.right)
            return set()

        return _extract_modules(expression)


# Convenience helpers
def P(module_name: Permissions, level: PermissionLevel) -> Permission:
    """Shorthand helper to construct a Permission."""
    return Permission(module_name, level)


def check_permission(
    expression: PermissionExpression, user_permissions: dict[str, list[int]]
) -> bool:
    """Shorthand helper to evaluate a permission expression."""
    return PermissionChecker.check(expression, user_permissions)
