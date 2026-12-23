#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : permission.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Permission domain service protocol interface
"""

from typing import Protocol

from domain.entity.permission_resource import DetailedPermissionNode, PermissionTreeNode


class IPermissionService(Protocol):
    """Domain contract for RBAC permission management and evaluation.

    Coordinates permission resource and role repositories without coupling to
    HTTP responses, authentication context, or request-level permission decorators.
    """

    async def get_permission_tree_for_role_creation(self) -> list[PermissionTreeNode]:
        """Return the full module permission tree with no levels selected."""
        ...

    async def get_role_permission_tree(self, role_id: int) -> list[PermissionTreeNode]:
        """Return the module permission tree with the role's current selections marked.

        Args:
            role_id: Role entity ID.

        Returns:
            Permission tree with selected levels; empty list if the role does not exist.
        """
        ...

    async def save_role_permissions(self, role_id: int, permissions: dict[str, list[int]]) -> bool:
        """Validate and replace a role's module permission mapping.

        Args:
            role_id: Role entity ID.
            permissions: Complete mapping of module code to granted permission levels.

        Returns:
            `True` if valid and saved; `False` if invalid, role not found, or save fails.
        """
        ...

    async def get_detailed_permissions_for_frontend(
        self, role_id: int
    ) -> list[DetailedPermissionNode]:
        """Convert a role's module permissions into a complete fine-grained tree.

        Args:
            role_id: Role entity ID.

        Returns:
            Fine-grained permission tree including both granted and ungranted nodes;
            empty list if the role does not exist.
        """
        ...

    async def get_filtered_detailed_permissions_for_frontend(
        self, role_id: int
    ) -> list[DetailedPermissionNode]:
        """Convert role permissions into a fine-grained tree containing only granted nodes."""
        ...

    async def get_user_detailed_permissions(
        self, user_permissions: dict[str, list[int]]
    ) -> list[DetailedPermissionNode]:
        """Convert aggregated user module permissions into a complete fine-grained tree."""
        ...

    async def get_user_filtered_detailed_permissions(
        self, user_permissions: dict[str, list[int]]
    ) -> list[DetailedPermissionNode]:
        """Convert user module permissions into a fine-grained tree with only granted nodes."""
        ...

    async def validate_user_permission(
        self,
        user_permissions: dict[str, list[int]],
        module_code: str,
        required_level: int,
    ) -> bool:
        """Check whether the user holds the required permission level for a module.

        Args:
            user_permissions: User module permission mapping.
            module_code: Module code to check.
            required_level: Exact permission level required.

        Returns:
            `True` if the module exists and includes `required_level`.
        """
        ...

    async def get_permission_summary(self, permissions: dict[str, list[int]]) -> dict[str, str]:
        """Format each module's permission levels into a human-readable summary."""
        ...

    async def merge_permissions(
        self, permissions_list: list[dict[str, list[int]]]
    ) -> dict[str, list[int]]:
        """Merge multiple permission mappings by taking the union of levels per module."""
        ...

    async def get_max_permission_level(
        self, permissions: dict[str, list[int]], module_code: str
    ) -> int:
        """Return the highest permission level granted for a module.

        Returns:
            `0` if the module is missing or has no granted levels.
        """
        ...
