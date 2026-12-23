#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : user.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : User repository protocol interface
"""

import builtins
from typing import Any, Protocol

from domain.entity.user import UserEntity
from domain.repo.interfaces.base import IBaseRepository
from domain.value_object.user_vo import UserInfoVO, UserMobileVO, UserSummaryVO


class IUserRepository(IBaseRepository, Protocol):
    """Persistence contract for users, role memberships, and notification contact projections.

    Uses user entity ID as the domain identifier for user queries, status
    updates, role associations, and notification channel projections. Password
    hashing, authorization decisions, and transaction commits are outside this interface.
    """

    async def get_by_id(self, user_id: int | str, id_type="entity_id") -> UserEntity:
        """Query a user by the specified identifier column.

        Args:
            user_id: Identifier value to look up.
            id_type: Column name on the user model, defaulting to `entity_id`.

        Returns:
            Matching user entity.

        Raises:
            NotFoundError: If the user does not exist.
            AttributeError: If `id_type` is not a valid attribute on the user model.
        """
        ...

    async def get_by_username(self, username: str) -> UserEntity | None:
        """Query a user by unique username, returning `None` if not found."""
        ...

    async def add(self, user_entity: UserEntity) -> None:
        """Add a new user to the current transaction.

        Args:
            user_entity: Validated user entity with a generated entity ID.

        Notes:
            This method does not flush or commit.
        """
        ...

    async def delete(self, user_id: int) -> int:
        """Delete a user by entity ID and return the number of affected rows."""
        ...

    async def batch_add(self, user_entity_list: list[UserEntity]) -> bool:
        """Batch insert or update users while preserving existing entity IDs.

        Args:
            user_entity_list: List of user entities to upsert.

        Returns:
            `True` once the batch upsert completes.
        """
        ...

    async def list(
        self,
        page: int | None = None,
        page_size: int | None = None,
        name: str | None = None,
        nick_name: str | None = None,
        mobile: str | None = None,
        user_id_list: list[int] | None = None,
        status: bool | None = None,
        excluded: bool = False,
    ) -> tuple[list[UserEntity], int]:
        """Filter users by criteria with optional pagination.

        Args:
            page: 1-based page number; takes effect when paired with `page_size`.
            page_size: Number of items per page.
            name: Substring filter for name.
            nick_name: Substring filter for nickname.
            mobile: Substring filter for mobile number.
            user_id_list: List of user entity IDs to include or exclude.
            status: Optional user status filter.
            excluded: If `True`, exclude `user_id_list`; otherwise include only them.

        Returns:
            Tuple of `(user_entities, total)`; `total` is `0` when pagination is not used.
        """
        ...

    async def user_role_relations(
        self, user_ids: builtins.list[int]
    ) -> dict[int, builtins.list[int]]:
        """Batch query user-to-role association mappings.

        Args:
            user_ids: List of user entity IDs.

        Returns:
            Mapping from user ID to list of role IDs.
        """
        ...

    async def has_role(self, user_id: int, role_id: int) -> bool:
        """Check whether a user is directly associated with the specified role."""
        ...

    async def save(self, user_entity: UserEntity) -> int:
        """Update non-null persistable fields of a user by entity ID.

        Args:
            user_entity: User entity containing the entity ID and fields to update.

        Returns:
            Number of affected user records.
        """
        ...

    async def update_related_roles(self, user_id: int, role_ids: builtins.list[int]) -> int:
        """Replace all direct role associations for a user with a new role list.

        Args:
            user_id: User entity ID.
            role_ids: Replacement role entity IDs; an empty list clears all associations.

        Returns:
            Number of previous association records deleted.
        """
        ...

    async def name_list(
        self, name: str | None = None, status: bool = True
    ) -> builtins.list[dict[str, Any]]:
        """Query user name options for selection lists.

        Args:
            name: Optional substring filter for name.
            status: User status to match.

        Returns:
            List of option dicts containing string `user_id` and `name`.
        """
        ...

    async def change_status(
        self, user_id_list: builtins.list[int], status: bool, current_user_name: str
    ) -> int:
        """Batch update user status and last operator.

        Args:
            user_id_list: List of user entity IDs to update.
            status: Target status.
            current_user_name: Operator name recorded in `last_operator`.

        Returns:
            Number of affected user records.
        """
        ...

    async def get_default_role_id(self, user_id: int) -> int:
        """Return the first role ID directly associated with the user.

        Raises:
            PermissionError: If the user has no associated roles.
        """
        ...

    async def get_summary_info(self, entity_id: int) -> UserSummaryVO:
        """Query ID and name summary for an enabled user.

        Raises:
            NotFoundError: If the user does not exist or is disabled.
        """
        ...

    async def get_user_mobile_by_id(self, entity_id: int) -> UserMobileVO:
        """Query ID, name, and mobile number for an enabled user.

        Raises:
            NotFoundError: If the user does not exist or is disabled.
        """
        ...

    async def get_user_by_mobile(self, mobile: str) -> UserInfoVO | None:
        """Query public profile info of an active user by mobile number.

        Returns:
            User info value object, or `None` if not found.
        """
        ...

    async def get_all_normal_users(self) -> builtins.list[dict[str, int]]:
        """Return a list of `entity_id` mappings for all active users."""
        ...
