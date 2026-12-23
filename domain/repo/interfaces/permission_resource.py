#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : permission_resource.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Permission resource repository protocol interface
"""

from typing import Protocol

from domain.entity.permission_resource import (
    DetailedPermissionNode,
    PermissionResourceEntity,
    PermissionTreeNode,
)


class IPermissionResourceRepository(Protocol):
    """Contract for querying permission resources, building trees, and converting permissions.

    Permission resources consist of module nodes and action nodes. This
    repository converts persisted resource structures into domain entities and
    frontend-ready trees, without making authorization decisions for the current user.
    """

    async def get_all_resources(self) -> list[PermissionResourceEntity]:
        """Return all permission resources for tree construction and integrity checks."""
        ...

    async def get_modules_only(self) -> list[PermissionResourceEntity]:
        """Return all permission resources of type module."""
        ...

    async def get_actions_only(self) -> list[PermissionResourceEntity]:
        """Return all permission resources of type action."""
        ...

    async def get_by_type_and_parent(
        self, resource_type: str, parent_id: int | None = None
    ) -> list[PermissionResourceEntity]:
        """Query permission resources by resource type and optional parent ID.

        Args:
            resource_type: Permission resource type (e.g., module or action).
            parent_id: Parent resource entity ID; `None` filters by type only.

        Returns:
            List of matching permission resource entities.
        """
        ...

    async def build_module_tree(self) -> list[PermissionTreeNode]:
        """Build the module permission tree for role permission configuration.

        Returns:
            Hierarchically organized root permission nodes, each with available levels.

        Notes:
            This method does not populate selected states for any role.
        """
        ...

    async def convert_coarse_to_detailed_permissions(
        self,
        coarse_permissions: dict[str, list[int]],
        filter_by_permission: bool = False,
    ) -> list[DetailedPermissionNode]:
        """Convert a coarse-grained module permission mapping into a detailed resource tree.

        Args:
            coarse_permissions: Mapping of module codes to lists of permission levels.
            filter_by_permission: When `True`, keep only authorized nodes and their required ancestors.

        Returns:
            Detailed permission tree containing module and action authorization states.
        """
        ...

    async def get_actions_by_module_and_level(
        self, module_code: str, level: int
    ) -> list[PermissionResourceEntity]:
        """Query action resources available for a module at the given permission level.

        Args:
            module_code: Module permission code.
            level: Coarse-grained permission level.

        Returns:
            Action resources belonging to the module that match the given level.
        """
        ...

    async def validate_module_permissions(self, permissions: dict[str, list[int]]) -> bool:
        """Validate that all module codes and permission levels exist in the current resource definitions.

        Args:
            permissions: Module permission mapping to validate.

        Returns:
            `True` if all module codes and levels are valid.
        """
        ...
