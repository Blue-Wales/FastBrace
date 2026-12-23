#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : role_repo.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Role repository implementation using SQLAlchemy and a closure table
"""

from collections import defaultdict
from itertools import chain

from sqlalchemy import select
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
    """Role repository implementation backed by SQLAlchemy and a closure table."""

    async def add(self, parent_role_id, role_entity: RoleEntity):
        """Insert a role and populate its self and ancestor closure relations."""
        try:
            role_obj = self._to_model(Role, role_entity)
            role_closure_relations = (
                self.db.query(RoleClosure).filter(RoleClosure.descendant == parent_role_id).all()
            )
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
            self.db.bulk_insert_mappings(RoleClosure, new_role_closure_relations)
        except IntegrityError:
            raise DuplicateEntryError("角色名称或角色编码不可以重复")
        return str(role_obj.entity_id)

    async def get_tree(self, root_id: int = 1):
        """Iteratively build a role tree from direct parent-child closure relations."""
        role_relations = (
            self.db.query(RoleClosure)
            .filter(RoleClosure.depth == 1)
            .order_by(RoleClosure.depth.desc())
            .all()
        )
        role_info = self.db.query(Role).all()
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
            # Attach root node directly as the tree root
            if parent is None and node.entity_id == root_id:
                tree = node

            # Append current node as a child of its parent
            if parent is not None:
                if parent.child_role is None:
                    parent.child_role = []
                parent.child_role.append(node)

            # Push child nodes onto the stack in iteration order
            for child_id in child_map.get(node.entity_id, []):
                stack.append((role_info_dict[child_id], node))
        return tree

    async def save(self, role_entity: RoleEntity):
        """Update role record fields from the entity."""
        update_data = role_entity.model_dump(exclude={"entity_id", "child_role", "related_users"})
        return (
            self.db.query(Role).filter(Role.entity_id == role_entity.entity_id).update(update_data)
        )

    async def user_id_list(self, role_ids: list[int]):
        """Query deduplicated user IDs associated with the given roles."""
        user_id_list = (
            self.db.query(UserRoleRelations.user_id)
            .filter(UserRoleRelations.role_id.in_(role_ids))
            .all()
        )
        return list(set(chain(*user_id_list)))

    async def all_role_map(self):
        """Query and build a mapping of role entities keyed by entity ID."""
        role_info = self.db.query(Role).all()
        return {role.entity_id: self._to_entity(role, RoleEntity) for role in role_info}

    async def get_by_id(self, role_id) -> RoleEntity:
        """Query a role and populate its associated users and child roles."""
        role_info = self.db.query(Role).filter(Role.entity_id == role_id).first()
        if not role_info:
            raise NotFoundError("角色不存在")
        role_entity = self._to_entity(role_info, RoleEntity)
        related_users = (
            self.db.query(UserRoleRelations.user_id)
            .filter(UserRoleRelations.role_id == role_id)
            .all()
        )
        role_entity.related_users = list(chain(*related_users))
        role_tree = await self.get_tree(role_id)
        if role_tree:
            role_entity.child_role = role_tree.child_role
        return role_entity

    async def remove(self, role_id: int):
        """Delete a role and its closure relations as a descendant."""
        role_result = self.db.query(Role).filter(Role.entity_id == role_id).delete()
        closure_result = (
            self.db.query(RoleClosure).filter(RoleClosure.descendant == role_id).delete()
        )
        return all([role_result, closure_result])

    async def add_users(self, role_id: int, user_ids: list[int]):
        """Batch upsert role-user associations."""
        role_user_dict = [{"role_id": role_id, "user_id": user_id} for user_id in user_ids]
        return self.batch_upsert(
            UserRoleRelations,
            role_user_dict,
            on_duplicate_key_list=["role_id", "user_id"],
        )

    async def remove_users(self, role_id: int, user_ids: list[int]):
        """Batch delete role-user associations."""
        return (
            self.db.query(UserRoleRelations)
            .filter(
                UserRoleRelations.role_id == role_id,
                UserRoleRelations.user_id.in_(user_ids),
            )
            .delete()
        )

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

        result = self.db.execute(user_query)
        return result.scalars().all()

    async def ancestor_role_user_id_list(self, role_ids: list[int]):
        """Query ancestor roles via the closure table and reuse user lookup."""
        if not role_ids:
            return []
        # Query ancestor role IDs
        query = select(RoleClosure.ancestor).where(
            RoleClosure.descendant.in_(role_ids), RoleClosure.depth > 0
        )
        result = self.db.execute(query)
        ancestor_role_ids = list(set(result.scalars().all()))
        if not ancestor_role_ids:
            return []
        # Reuse existing lookup to fetch user IDs for these ancestor roles
        return await self.user_id_list(ancestor_role_ids)

    async def get_user_role_names(self, user_id: int) -> list[UserRoleRelations]:
        """Query role ID rows associated with a user."""
        stmt = select(UserRoleRelations.role_id).where(UserRoleRelations.user_id == user_id)
        return self.db.execute(stmt).all()
