#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : role.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Role repository protocol interface
"""

from typing import Protocol

from domain.entity.role import RoleEntity


class IRoleRepository(Protocol):
    """Persistence contract for roles, closure trees, and user-role memberships.

    All role relationships reference role entity IDs. This repository handles
    data access for tree relations and user memberships; creation, deletion,
    and authorization checks are handled by the application layer.
    """

    async def add(self, parent_role_id: int, role_entity: RoleEntity) -> str:
        """Create a role and maintain its closure-table relations with its parent role.

        Args:
            parent_role_id: Parent role entity ID.
            role_entity: New role entity with a generated entity ID.

        Returns:
            String representation of the new role entity ID.

        Raises:
            DuplicateEntryError: If the role name or code conflicts.
        """
        ...

    async def get_tree(self, root_id: int = 1) -> RoleEntity | None:
        """Query the complete role tree rooted at the specified role.

        Args:
            root_id: Root role entity ID.

        Returns:
            Root role entity with `child_role` populated.

        Raises:
            NotFoundError: If the root role does not exist.
        """
        ...

    async def save(self, role_entity: RoleEntity) -> int:
        """Update persistable fields of a role by entity ID.

        Args:
            role_entity: Role entity with updated field values; tree and user relation fields are ignored.

        Returns:
            Number of affected role records.
        """
        ...

    async def user_id_list(self, role_ids: list[int]) -> list[int]:
        """Query deduplicated user IDs associated with any of the specified roles.

        Args:
            role_ids: List of role entity IDs.
        """
        ...

    async def get_by_id(self, role_id: int) -> RoleEntity:
        """Query role details, direct child roles, and associated users.

        Args:
            role_id: Role entity ID.

        Returns:
            Role entity with `child_role` and `related_users` populated.

        Raises:
            NotFoundError: If the target role does not exist.
        """
        ...

    async def remove(self, role_id: int) -> bool:
        """Delete a role and its closure-table rows as a descendant.

        Args:
            role_id: Role entity ID to delete.

        Returns:
            `True` if both the role record and closure relations were deleted.
        """
        ...

    async def add_users(self, role_id: int, user_ids: list[int]) -> int:
        """Batch associate users with a role.

        Args:
            role_id: Target role entity ID.
            user_ids: List of user entity IDs to associate.

        Returns:
            Number of affected rows reported by the database.
        """
        ...

    async def remove_users(self, role_id: int, user_ids: list[int]) -> int:
        """Batch remove user associations from a role.

        Args:
            role_id: Target role entity ID.
            user_ids: List of user entity IDs to dissociate.

        Returns:
            Number of deleted association records.
        """
        ...

    async def all_role_map(self) -> dict[int, RoleEntity]:
        """Return a mapping of all roles keyed by role entity ID."""
        ...

    async def child_role_user_id_list(self, role_id: int, depth: int | None = None) -> list[int]:
        """Query deduplicated user IDs associated with descendant roles.

        Args:
            role_id: Starting role entity ID.
            depth: Optional maximum descendant depth; if omitted, queries all strict descendants.

        Returns:
            Deduplicated list of user IDs under matching descendant roles.
        """
        ...

    async def ancestor_role_user_id_list(self, role_ids: list[int]) -> list[int]:
        """Query users associated with all ancestor roles of the specified roles.

        Args:
            role_ids: List of role entity IDs whose ancestors are looked up.

        Returns:
            Deduplicated list of user IDs under all ancestor roles.
        """
        ...

    async def get_user_role_names(self, user_id: int) -> list:
        """Query role ID rows associated with a user.

        Args:
            user_id: User entity ID.

        Returns:
            List of query rows containing `role_id`; role names are resolved by the caller via the role map.
        """
        ...
