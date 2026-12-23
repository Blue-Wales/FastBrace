#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : permission_resource_repo.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Permission resource repository implementation
"""

from collections import defaultdict

from loguru import logger

from domain.entity.permission_resource import (
    DetailedPermissionNode,
    PermissionResourceEntity,
    PermissionTreeNode,
)
from domain.repo.base import BaseRepository
from infrastructure.core.container import repository_factory
from infrastructure.core.enum_var import BeanScope
from infrastructure.models.permission_resources import PermissionResources


@repository_factory.autowire("permission_resource_repo", scope=BeanScope.PROTOTYPE.value)
class PermissionResourceRepository(BaseRepository):
    """Permission resource repository."""

    async def get_all_resources(self) -> list[PermissionResourceEntity]:
        """Return all permission resources."""
        resources = self.db.query(PermissionResources).all()
        return [self._to_entity(resource, PermissionResourceEntity) for resource in resources]

    async def get_modules_only(self) -> list[PermissionResourceEntity]:
        """Return all module-type permission resources."""
        resources = (
            self.db.query(PermissionResources)
            .filter(PermissionResources.resource_type == "module")
            .all()
        )
        return [self._to_entity(resource, PermissionResourceEntity) for resource in resources]

    async def get_actions_only(self) -> list[PermissionResourceEntity]:
        """Return all action-type permission resources."""
        resources = (
            self.db.query(PermissionResources)
            .filter(PermissionResources.resource_type == "action")
            .all()
        )
        return [self._to_entity(resource, PermissionResourceEntity) for resource in resources]

    async def get_by_type_and_parent(
        self, resource_type: str, parent_id: int | None = None
    ) -> list[PermissionResourceEntity]:
        """Query permission resources by resource type and parent ID."""
        query = self.db.query(PermissionResources).filter(
            PermissionResources.resource_type == resource_type
        )

        if parent_id is not None:
            query = query.filter(PermissionResources.parent_id == parent_id)
        else:
            query = query.filter(PermissionResources.parent_id.is_(None))

        resources = query.all()
        return [self._to_entity(resource, PermissionResourceEntity) for resource in resources]

    async def build_module_tree(self) -> list[PermissionTreeNode]:
        """Build the module permission tree for selecting permissions during role creation."""
        modules = await self.get_modules_only()

        # Build parent-child relationship mapping
        children_map = defaultdict(list)
        node_map = {}

        for module in modules:
            # Create permission tree node
            node = PermissionTreeNode(
                entity_id=module.entity_id,
                name=module.name,
                code=module.code,
                description=module.description,
                resource_type=module.resource_type,
                parent_id=module.parent_id,
                depth=module.depth,
                level=module.level,
                route_path=module.route_path,
                route_name=module.route_name,
                component=module.component,
                redirect=module.redirect,
                icon=module.icon,
                sort_order=module.sort_order,
                is_hidden=module.is_hidden,
                keep_alive=module.keep_alive,
                meta=module.meta,
                available_levels=self._get_available_levels(module.depth),
                selected_levels=[],
                children=[],
            )

            node_map[module.entity_id] = node

            if module.parent_id:
                children_map[module.parent_id].append(node)

        # Assemble tree structure and sort by menu weight
        for parent_id, children in children_map.items():
            if parent_id in node_map:
                node_map[parent_id].children = sorted(
                    children, key=lambda item: (item.sort_order, item.entity_id)
                )

        # Return root nodes
        return sorted(
            [node for node in node_map.values() if node.parent_id is None],
            key=lambda item: (item.sort_order, item.entity_id),
        )

    def _get_available_levels(self, depth: int) -> list[int]:
        """Return available permission levels based on module depth."""
        if depth == 1:
            return [1]  # Depth-1 modules only expose level 1
        if depth == 2:
            return [1, 2, 3]  # Depth-2 modules expose levels 1, 2, and 3
        return [1, 2, 3]  # Default to all levels

    async def convert_coarse_to_detailed_permissions(
        self,
        coarse_permissions: dict[str, list[int]],
        filter_by_permission: bool = False,
    ) -> list[DetailedPermissionNode]:
        """Convert coarse-grained permissions into a detailed permission tree."""
        # Fetch all permission resources
        all_resources = await self.get_all_resources()

        # Build code-to-entity lookup map
        code_to_entity = {resource.code: resource for resource in all_resources}

        # Build parent-child relationship mapping
        children_map = defaultdict(list)
        node_map = {}

        for resource in all_resources:
            # Determine permission level
            permission_level = 0
            has_permission = False

            if resource.resource_type == "module":
                # Module type: check coarse-grained permissions
                if resource.code in coarse_permissions:
                    has_permission = True
                    permission_level = max(coarse_permissions[resource.code])
            else:
                # Action type: infer from parent module permissions
                parent_code = self._get_parent_module_code(resource, code_to_entity)
                if parent_code and parent_code in coarse_permissions:
                    # Check whether the required permission level is granted
                    required_level = resource.level
                    if required_level in coarse_permissions[parent_code]:
                        has_permission = True
                        permission_level = required_level

            # Skip unauthorized nodes when filtering is enabled
            if filter_by_permission and not has_permission:
                continue

            # Create detailed permission node
            node = DetailedPermissionNode(
                entity_id=resource.entity_id,
                name=resource.name,
                code=resource.code,
                description=resource.description,
                resource_type=resource.resource_type,
                parent_id=resource.parent_id,
                depth=resource.depth,
                level=resource.level,
                route_path=resource.route_path,
                route_name=resource.route_name,
                component=resource.component,
                redirect=resource.redirect,
                icon=resource.icon,
                sort_order=resource.sort_order,
                is_hidden=resource.is_hidden,
                keep_alive=resource.keep_alive,
                meta=resource.meta,
                permission_level=permission_level,
                children=[],
                action=[],
            )

            node_map[resource.entity_id] = node

            if resource.parent_id:
                children_map[resource.parent_id].append(node)

        if filter_by_permission:
            self._ensure_parent_nodes_exist(
                node_map,
                children_map,
                all_resources,
                coarse_permissions,
                code_to_entity,
            )

        # Assemble tree structure: place children into parent fields by resource type
        for parent_id, children in children_map.items():
            if parent_id in node_map:
                parent_node = node_map[parent_id]

                # Split children: modules go into `children`, actions go into `action`
                child_modules = sorted(
                    [child for child in children if child.resource_type == "module"],
                    key=lambda item: (item.sort_order, item.entity_id),
                )
                child_actions = sorted(
                    [child for child in children if child.resource_type == "action"],
                    key=lambda item: (item.sort_order, item.entity_id),
                )

                parent_node.children = child_modules
                parent_node.action = child_actions

        # Return root nodes
        return sorted(
            [node for node in node_map.values() if node.parent_id is None],
            key=lambda item: (item.sort_order, item.entity_id),
        )

    def _ensure_parent_nodes_exist(
        self,
        node_map: dict[int, DetailedPermissionNode],
        children_map: defaultdict,
        all_resources: list[PermissionResourceEntity],
        coarse_permissions: dict[str, list[int]],
        code_to_entity: dict[str, PermissionResourceEntity],
    ):
        """Ensure parent nodes exist for all authorized child nodes."""
        # Build resource ID-to-entity lookup map
        id_to_resource = {resource.entity_id: resource for resource in all_resources}

        # Recursively add missing parent nodes
        def add_missing_parents(node_id: int):
            if node_id in node_map:
                return

            resource = id_to_resource.get(node_id)
            if not resource:
                return

            # Ensure this node's parent exists first
            if resource.parent_id:
                add_missing_parents(resource.parent_id)

            # Determine permission level for the current node
            permission_level = 0

            if resource.resource_type == "module":
                if resource.code in coarse_permissions:
                    permission_level = max(coarse_permissions[resource.code])
            else:
                parent_code = self._get_parent_module_code(resource, code_to_entity)
                if parent_code and parent_code in coarse_permissions:
                    required_level = resource.level
                    if required_level in coarse_permissions[parent_code]:
                        permission_level = required_level

            # Create node
            node = DetailedPermissionNode(
                entity_id=resource.entity_id,
                name=resource.name,
                code=resource.code,
                description=resource.description,
                resource_type=resource.resource_type,
                parent_id=resource.parent_id,
                depth=resource.depth,
                level=resource.level,
                route_path=resource.route_path,
                route_name=resource.route_name,
                component=resource.component,
                redirect=resource.redirect,
                icon=resource.icon,
                sort_order=resource.sort_order,
                is_hidden=resource.is_hidden,
                keep_alive=resource.keep_alive,
                meta=resource.meta,
                permission_level=permission_level,
                children=[],
                action=[],
            )

            node_map[resource.entity_id] = node

            if resource.parent_id:
                children_map[resource.parent_id].append(node)

        # Collect all needed parent IDs and add them recursively
        needed_parent_ids = set()
        for node in list(node_map.values()):
            if node.parent_id:
                needed_parent_ids.add(node.parent_id)

        for parent_id in needed_parent_ids:
            add_missing_parents(parent_id)

    def _get_parent_module_code(
        self,
        resource: PermissionResourceEntity,
        code_to_entity: dict[str, PermissionResourceEntity],
    ) -> str | None:
        """Return the code of the nearest ancestor module."""
        if resource.parent_id is None:
            return None

        # Look up parent resource
        parent = next(
            (r for r in code_to_entity.values() if r.entity_id == resource.parent_id),
            None,
        )
        if parent is None:
            return None

        # Return its code if the parent is a module
        if parent.resource_type == "module":
            return parent.code

        # Recurse upward if the parent is not a module
        return self._get_parent_module_code(parent, code_to_entity)

    async def get_actions_by_module_and_level(
        self, module_code: str, level: int
    ) -> list[PermissionResourceEntity]:
        """Query action permissions for a given module and permission level."""
        # Fetch the module first
        module = (
            self.db.query(PermissionResources)
            .filter(
                PermissionResources.code == module_code,
                PermissionResources.resource_type == "module",
            )
            .first()
        )

        if not module:
            return []

        # Fetch all actions under this module with the specified level
        actions = (
            self.db.query(PermissionResources)
            .filter(
                PermissionResources.parent_id == module.entity_id,
                PermissionResources.resource_type == "action",
                PermissionResources.level == level,
            )
            .all()
        )

        return [self._to_entity(action, PermissionResourceEntity) for action in actions]

    async def validate_module_permissions(self, permissions: dict[str, list[int]]) -> bool:
        """Validate module permission codes and levels."""
        modules = await self.get_modules_only()
        module_codes = {module.code for module in modules}

        for module_code, levels in permissions.items():
            # Check if the module exists
            if module_code not in module_codes:
                logger.warning(f"未知模块代码: {module_code}")
                return False

            # Check if each permission level is valid
            for level in levels:
                if level not in [1, 2, 3]:
                    logger.warning(f"无效的权限级别: {level}")
                    return False

        return True
