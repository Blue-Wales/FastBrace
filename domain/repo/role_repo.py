#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : role_repo.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Async SQLAlchemy 2.0 role repository implementation using a closure table
"""

from collections import defaultdict

from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from domain.entity.role import RoleEntity
from domain.repo.base import BaseRepository
from infrastructure.core.container import repository_factory
from infrastructure.core.enum_var import BeanScope
from infrastructure.core.error_handler import DuplicateEntryError, NotFoundError
from infrastructure.models.role import Role, RoleClosure
from infrastructure.models.user import UserRoleRelations


@repository_factory.autowire("role_repo", scope=BeanScope.PROTOTYPE.value)
class RoleRepository(BaseRepository):
    """Async role repository implementation backed by SQLAlchemy 2.0 and a closure table."""

    async def add(self, parent_role_id, role_entity: RoleEntity):
        """Insert a role and populate its self and ancestor closure relations."""
        try:
            role_obj = self._to_model(Role, role_entity)
            closure_stmt = select(RoleClosure).where(RoleClosure.descendant == parent_role_id)
            role_closure_relations = (await self.db.execute(closure_stmt)).scalars().all()
            new_role_closure_relations = [
                {"ancestor": role_obj.entity_id, "descendant": role_obj.entity_id, "depth": 0},
            ]
            for role_closure_relation in role_closure_relations:
                new_role_closure_relations.append(
                    {
                        "ancestor": role_closure_relation.ancestor,
                        "descendant": role_obj.entity_id,
                        "depth": role_closure_relation.depth + 1,
                    }
                )
            self.db.add(role_obj)
            await self.db.execute(insert(RoleClosure), new_role_closure_relations)
            await self.db.flush()
        except IntegrityError:
            raise DuplicateEntryError("角色名称或角色编码不可以重复")
        return str(role_obj.entity_id)

    async def get_tree(self, root_id: int = 1):
        """Iteratively build a role tree from direct parent-child closure relations."""
        relations_stmt = (
            select(RoleClosure)
            .where(RoleClosure.depth == 1)
            .order_by(RoleClosure.depth.desc())
        )
        role_relations = (await self.db.execute(relations_stmt)).scalars().all()
        role_info = (await self.db.execute(select(Role))).scalars().all()
        role_info_dict = {role.entity_id: self._to_entity(role, RoleEntity) for role in role_info}
        child_map = defaultdict(list)
        for role_relation in role_relations:
            child_map[role_relation.ancestor].append(role_relation.descendant)

        stack = []
        tree = None

        root_role = role_info_dict.get(root_id)
        if not root_role:
            raise NotFoundError("角色不存在")

        stack.append((root_role, None))

        while stack:
            node, parent = stack.pop()
            if parent is None and node.entity_id == root_id:
                tree = node

            if parent is not None:
                if parent.child_role is None:
                    parent.child_role = []
                parent.child_role.append(node)

            for child_id in child_map.get(node.entity_id, []):
                stack.append((role_info_dict[child_id], node))
        return tree

    async def save(self, role_entity: RoleEntity):
        """Update role record fields from the entity."""
        update_data = role_entity.model_dump(exclude={"entity_id", "child_role", "related_users"})
        stmt = update(Role).where(Role.entity_id == role_entity.entity_id).values(**update_data)
        result = await self.db.execute(stmt)
        return result.rowcount

    async def user_id_list(self, role_ids: list[int]):
        """Query deduplicated user IDs associated with the given roles."""
        if not role_ids:
            return []
        stmt = select(UserRoleRelations.user_id).where(UserRoleRelations.role_id.in_(role_ids))
        user_ids = (await self.db.execute(stmt)).scalars().all()
        return list(set(user_ids))

    async def all_role_map(self):
        """Query and build a mapping of role entities keyed by entity ID."""
        role_info = (await self.db.execute(select(Role))).scalars().all()
        return {role.entity_id: self._to_entity(role, RoleEntity) for role in role_info}

    async def get_by_id(self, role_id) -> RoleEntity:
        """Query a role and populate its associated users and child roles."""
        stmt = select(Role).where(Role.entity_id == role_id)
        role_info = (await self.db.execute(stmt)).scalars().first()
        if not role_info:
            raise NotFoundError("角色不存在")
        role_entity = self._to_entity(role_info, RoleEntity)
        users_stmt = select(UserRoleRelations.user_id).where(UserRoleRelations.role_id == role_id)
        role_entity.related_users = list((await self.db.execute(users_stmt)).scalars().all())
        role_tree = await self.get_tree(role_id)
        if role_tree:
            role_entity.child_role = role_tree.child_role
        return role_entity

    async def remove(self, role_id: int):
        """Delete a role and its closure relations as a descendant."""
        role_result = (
            await self.db.execute(delete(Role).where(Role.entity_id == role_id))
        ).rowcount
        closure_result = (
            await self.db.execute(delete(RoleClosure).where(RoleClosure.descendant == role_id))
        ).rowcount
        return all([role_result, closure_result])

    async def add_users(self, role_id: int, user_ids: list[int]):
        """Batch upsert role-user associations."""
        if not user_ids:
            return 0
        role_user_dict = [{"role_id": role_id, "user_id": user_id} for user_id in user_ids]
        return await self.batch_upsert(
            UserRoleRelations,
            role_user_dict,
            on_duplicate_key_list=["role_id", "user_id"],
            conflict_columns=["role_id", "user_id"],
        )

    async def remove_users(self, role_id: int, user_ids: list[int]):
        """Batch delete role-user associations."""
        if not user_ids:
            return 0
        stmt = delete(UserRoleRelations).where(
            UserRoleRelations.role_id == role_id,
            UserRoleRelations.user_id.in_(user_ids),
        )
        result = await self.db.execute(stmt)
        return result.rowcount

    async def child_role_user_id_list(self, role_id: int, depth: int | None = None):
        """Query user IDs associated with descendant roles via a closure-table subquery."""
        query = select(RoleClosure.descendant).where(RoleClosure.ancestor == role_id)

        if depth is not None:
            query = query.where(RoleClosure.depth <= depth)
        else:
            query = query.where(RoleClosure.depth > 0)

        subquery = query.subquery()

        user_query = (
            select(UserRoleRelations.user_id)
            .where(UserRoleRelations.role_id.in_(select(subquery.c.descendant)))
            .distinct()
        )

        result = await self.db.execute(user_query)
        return list(result.scalars().all())

    async def ancestor_role_user_id_list(self, role_ids: list[int]):
        """Query ancestor roles via the closure table and reuse user lookup."""
        if not role_ids:
            return []
        query = select(RoleClosure.ancestor).where(
            RoleClosure.descendant.in_(role_ids), RoleClosure.depth > 0
        )
        result = await self.db.execute(query)
        ancestor_role_ids = list(set(result.scalars().all()))
        if not ancestor_role_ids:
            return []
        return await self.user_id_list(ancestor_role_ids)

    async def get_user_role_names(self, user_id: int):
        """Query role ID rows associated with a user."""
        stmt = select(UserRoleRelations.role_id).where(UserRoleRelations.user_id == user_id)
        return (await self.db.execute(stmt)).all()
