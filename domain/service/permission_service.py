#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : permission_service.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Permission domain service
"""

from loguru import logger

from domain.entity.permission_resource import DetailedPermissionNode, PermissionTreeNode
from domain.repo.interfaces.permission_resource import IPermissionResourceRepository
from domain.repo.interfaces.role import IRoleRepository
from infrastructure.core.container import domain_service_factory
from infrastructure.core.enum_var import BeanScope


@domain_service_factory.autowire("permission_service", scope=BeanScope.PROTOTYPE.value)
class PermissionService:
    """Permission domain service."""

    def __init__(self, permission_repo: IPermissionResourceRepository, role_repo: IRoleRepository):
        self.permission_repo = permission_repo
        self.role_repo = role_repo

    async def get_permission_tree_for_role_creation(self) -> list[PermissionTreeNode]:
        """Get the permission tree for role creation."""
        try:
            return await self.permission_repo.build_module_tree()
        except Exception as e:
            logger.error(f"构建权限树失败: {e}")
            raise

    async def get_role_permission_tree(self, role_id: int) -> list[PermissionTreeNode]:
        """Get a role's permission tree with selected levels marked."""
        try:
            # Fetch role details
            role = await self.role_repo.get_by_id(role_id)
            if not role:
                logger.warning(f"角色 {role_id} 不存在")
                return []

            # Build module permission tree
            tree = await self.permission_repo.build_module_tree()

            # Mark selected permission levels
            self._set_selected_permissions(tree, role.permissions)

            return tree
        except Exception as e:
            logger.error(f"获取角色 {role_id} 的权限树失败: {e}")
            raise

    def _set_selected_permissions(
        self, tree: list[PermissionTreeNode], role_permissions: dict[str, list[int]]
    ):
        """Recursively mark selected permission levels on the tree."""
        for node in tree:
            if node.code in role_permissions:
                node.selected_levels = role_permissions[node.code]

            # Process child nodes recursively
            if node.children:
                self._set_selected_permissions(node.children, role_permissions)

    async def save_role_permissions(self, role_id: int, permissions: dict[str, list[int]]) -> bool:
        """Validate and save permissions for a role."""
        try:
            # Validate module permissions
            if not await self.permission_repo.validate_module_permissions(permissions):
                logger.warning(f"角色 {role_id} 的权限无效")
                return False

            # Fetch role entity
            role = await self.role_repo.get_by_id(role_id)
            if not role:
                logger.warning(f"角色 {role_id} 不存在")
                return False

            # Update permissions
            role.permissions = permissions

            # Persist to database
            result = await self.role_repo.save(role)

            if result:
                return True
            logger.error(f"保存角色 {role_id} 的权限失败")
            return False

        except Exception as e:
            logger.error(f"保存角色权限失败: {e}")
            return False

    async def get_detailed_permissions_for_frontend(
        self, role_id: int
    ) -> list[DetailedPermissionNode]:
        """Get the complete fine-grained permission tree for frontend rendering."""
        try:
            # Fetch role details
            role = await self.role_repo.get_by_id(role_id)
            if not role:
                logger.warning(f"角色 {role_id} 不存在")
                return []

            # Convert to fine-grained permissions
            return await self.permission_repo.convert_coarse_to_detailed_permissions(
                role.permissions
            )
        except Exception as e:
            logger.error(f"获取角色 {role_id} 的细粒度权限失败: {e}")
            raise

    async def get_filtered_detailed_permissions_for_frontend(
        self, role_id: int
    ) -> list[DetailedPermissionNode]:
        """Get the filtered fine-grained permission tree (granted nodes only)."""
        try:
            # Fetch role details
            role = await self.role_repo.get_by_id(role_id)
            if not role:
                logger.warning(f"角色 {role_id} 不存在")
                return []

            # Convert to fine-grained permissions, returning only granted nodes
            return await self.permission_repo.convert_coarse_to_detailed_permissions(
                role.permissions, filter_by_permission=True
            )
        except Exception as e:
            logger.error(f"获取角色 {role_id} 的过滤后细粒度权限失败: {e}")
            raise

    async def get_user_detailed_permissions(
        self, user_permissions: dict[str, list[int]]
    ) -> list[DetailedPermissionNode]:
        """Get fine-grained permissions for a user (for frontend access control)."""
        try:
            # Convert to fine-grained permissions
            return await self.permission_repo.convert_coarse_to_detailed_permissions(
                user_permissions
            )
        except Exception as e:
            logger.error(f"获取用户的细粒度权限失败: {e}")
            raise

    async def get_user_filtered_detailed_permissions(
        self, user_permissions: dict[str, list[int]]
    ) -> list[DetailedPermissionNode]:
        """Get filtered fine-grained permissions for a user (granted nodes only)."""
        try:
            # Convert to fine-grained permissions, returning only granted nodes
            return await self.permission_repo.convert_coarse_to_detailed_permissions(
                user_permissions, filter_by_permission=True
            )
        except Exception as e:
            logger.error(f"获取用户的过滤后细粒度权限失败: {e}")
            raise

    async def validate_user_permission(
        self,
        user_permissions: dict[str, list[int]],
        module_code: str,
        required_level: int,
    ) -> bool:
        """Check whether a user has the required permission level for a module."""
        try:
            if module_code not in user_permissions:
                return False

            return required_level in user_permissions[module_code]
        except Exception as e:
            logger.error(f"验证用户权限失败: {e}")
            return False

    async def get_permission_summary(self, permissions: dict[str, list[int]]) -> dict[str, str]:
        """Build a display summary of permissions per module."""
        try:
            summary = {}

            for module_code, levels in permissions.items():
                level_names = []
                for level in levels:
                    if level == 1:
                        level_names.append("查看")
                    elif level == 2:
                        level_names.append("操作")
                    elif level == 3:
                        level_names.append("导出")

                summary[module_code] = ", ".join(level_names)

            return summary
        except Exception as e:
            logger.error(f"获取权限摘要失败: {e}")
            return {}

    async def merge_permissions(
        self, permissions_list: list[dict[str, list[int]]]
    ) -> dict[str, list[int]]:
        """Merge multiple permission sets by taking the union of levels."""
        try:
            merged = {}

            for permissions in permissions_list:
                for module_code, levels in permissions.items():
                    if module_code not in merged:
                        merged[module_code] = []

                    # Merge and deduplicate permission levels
                    merged[module_code] = list(set(merged[module_code] + levels))

            return merged
        except Exception as e:
            logger.error(f"合并权限失败: {e}")
            return {}

    async def get_max_permission_level(
        self, permissions: dict[str, list[int]], module_code: str
    ) -> int:
        """Return the user's highest permission level for the given module."""
        try:
            if module_code not in permissions:
                return 0

            return max(permissions[module_code]) if permissions[module_code] else 0
        except Exception as e:
            logger.error(f"获取用户在指定模块的最大权限级别失败: {e}")
            return 0
