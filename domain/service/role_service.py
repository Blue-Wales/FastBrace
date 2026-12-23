#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : role_service.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Role domain service
"""

from domain.repo.interfaces.role import IRoleRepository
from domain.service.base import BaseService
from infrastructure.core.container import domain_service_factory
from infrastructure.core.enum_var import BeanScope


@domain_service_factory.autowire("role_domain_service", scope=BeanScope.PROTOTYPE.value)
class RoleService(BaseService):
    """Domain service for role relationship queries."""

    async def get_relation_users(self, role_repo: IRoleRepository, role_ids: list[int]):
        """Aggregate and deduplicate user IDs associated with the given roles."""
        if len(role_ids) == 0:
            return []
        users_id_list = []
        for role_id in role_ids:
            role_entity = await role_repo.get_by_id(role_id=role_id)
            if role_entity is None:
                continue
            users_id_list.extend(role_entity.related_users)
        return list(set(users_id_list))

    async def get_role_info(self, role_repo: IRoleRepository):
        """Return the repository's mapping of role IDs to role entities."""
        return await role_repo.all_role_map()

    async def get_child_users_id(self, role_repo: IRoleRepository, role_id: int):
        """Query user IDs associated with descendant roles via the closure table."""
        return await role_repo.child_role_user_id_list(role_id=role_id)

    async def fill_user_role_names(self, user_id: int, role_repo: IRoleRepository):
        """Resolve a user's role relation rows into role names."""
        role_map = await role_repo.all_role_map()
        user_role_relations = await role_repo.get_user_role_names(user_id)
        role_names = []
        for role_relation in user_role_relations:
            role_id = role_relation.role_id
            if role_id in role_map:
                role_names.append(role_map[role_id].name)
        return role_names
