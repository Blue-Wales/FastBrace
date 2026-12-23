#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : user_repo.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Async SQLAlchemy 2.0 user repository implementation
"""

import builtins
from collections import defaultdict
from functools import partial
from typing import Any

from sqlalchemy import and_, delete, func, select, update

from domain.entity.user import UserEntity
from domain.repo.base import BaseRepository
from domain.value_object.user_vo import UserInfoVO, UserMobileVO, UserSummaryVO
from infrastructure.core.container import repository_factory
from infrastructure.core.enum_var import BeanScope
from infrastructure.core.error_handler import NotFoundError
from infrastructure.models.user import User, UserRoleRelations


def save_origin_entity_id(
    user_entity: UserEntity,
    exist_users_dict: dict | None = None,
    include_columns: list[str] | None = None,
) -> dict[str, Any]:
    """Reuse existing user entity IDs during batch import and filter to table columns."""
    if exist_users_dict and user_entity.username in exist_users_dict:
        user_entity.entity_id = exist_users_dict[user_entity.username]
    include_set = set(include_columns) if include_columns else None
    return user_entity.model_dump(include=include_set)


@repository_factory.autowire("user_repo", scope=BeanScope.PROTOTYPE.value)
class UserRepository(BaseRepository):
    """Async SQLAlchemy 2.0 user repository implementation."""

    async def get_by_id(self, user_id: int | str, id_type: str = "entity_id") -> UserEntity:
        """Query a user by the caller-specified model column."""
        stmt = select(User).where(getattr(User, id_type) == user_id)
        user_obj = (await self.db.execute(stmt)).scalars().first()
        if not user_obj:
            raise NotFoundError("用户不存在")
        return self._to_entity(user_obj, UserEntity)

    async def get_by_username(self, username: str) -> UserEntity | None:
        """Query a user by unique username and convert to an entity."""
        stmt = select(User).where(User.username == username)
        user_obj = (await self.db.execute(stmt)).scalars().first()
        if not user_obj:
            return None
        return self._to_entity(user_obj, UserEntity)

    async def add(self, user_entity: UserEntity):
        """Convert a user entity to an ORM model and add it to the async session."""
        self.db.add(self._to_model(User, user_entity))

    async def delete(self, user_id: int) -> int:
        """Delete a user by entity ID."""
        stmt = delete(User).where(User.entity_id == user_id)
        result = await self.db.execute(stmt)
        return result.rowcount

    async def batch_add(self, user_entity_list: list[UserEntity]):
        """Batch upsert users while reusing existing entity IDs."""
        stmt = select(User.username, User.entity_id)
        exist_users_list = (await self.db.execute(stmt)).all()
        exist_users_dict = {row[0]: row[1] for row in exist_users_list}
        include_columns = [column.name for column in User.__table__.columns]
        user_data_list = list(
            map(
                partial(
                    save_origin_entity_id,
                    exist_users_dict=exist_users_dict,
                    include_columns=include_columns,
                ),
                user_entity_list,
            )
        )
        await self.batch_upsert(
            User,
            user_data_list,
            ["username", "entity_id"],
            conflict_columns=["username"],
        )
        return True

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
        """Combine filter criteria and execute optional pagination."""
        stmt = select(User).order_by(User.entity_id.desc())
        total = 0
        if status is not None:
            stmt = stmt.where(User.status == status)
        if name is not None:
            stmt = stmt.where(User.name.like(f"%{name}%"))
        if nick_name is not None:
            stmt = stmt.where(User.nick_name.like(f"%{nick_name}%"))
        if mobile is not None:
            stmt = stmt.where(User.mobile.like(f"%{mobile}%"))
        if user_id_list and excluded:
            stmt = stmt.where(~User.entity_id.in_(user_id_list))
        elif user_id_list:
            stmt = stmt.where(User.entity_id.in_(user_id_list))
        if page is not None and page_size is not None:
            count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
            total = (await self.db.execute(count_stmt)).scalar_one()
            stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        result = (await self.db.execute(stmt)).scalars().all()
        return [self._to_entity(user_obj, UserEntity) for user_obj in result], total

    async def user_role_relations(
        self, user_ids: builtins.list[int]
    ) -> dict[int, builtins.list[int]]:
        """Query and aggregate user-to-role ID mappings."""
        user_role_map: dict[int, builtins.list[int]] = defaultdict(list)
        if not user_ids:
            return user_role_map
        stmt = select(UserRoleRelations).where(UserRoleRelations.user_id.in_(user_ids))
        relations = (await self.db.execute(stmt)).scalars().all()
        for relation in relations:
            user_role_map[int(relation.user_id)].append(int(relation.role_id))
        return user_role_map

    async def has_role(self, user_id: int, role_id: int) -> bool:
        """Check user-role membership by testing association record existence."""
        stmt = select(UserRoleRelations).where(
            UserRoleRelations.user_id == user_id,
            UserRoleRelations.role_id == role_id,
        )
        relation = (await self.db.execute(stmt)).scalars().first()
        return relation is not None

    async def save(self, user_entity: UserEntity):
        """Update non-null user attributes restricted to table columns."""
        update_data = user_entity.model_dump(
            include={c.name for c in User.__table__.columns},
            exclude={"entity_id"},
            exclude_none=True,
        )
        stmt = update(User).where(User.entity_id == user_entity.entity_id).values(**update_data)
        result = await self.db.execute(stmt)
        return result.rowcount

    async def change_status(
        self, user_id_list: builtins.list[int], status: bool, current_user_name: str
    ) -> int:
        """Update user status in bulk."""
        if not user_id_list:
            return 0
        stmt = (
            update(User)
            .where(User.entity_id.in_(user_id_list))
            .values(status=status, last_operator=current_user_name)
        )
        result = await self.db.execute(stmt)
        return result.rowcount

    async def update_related_roles(self, user_id: int, role_ids: builtins.list[int]):
        """Rebuild user-role relations after removing existing associations."""
        delete_stmt = delete(UserRoleRelations).where(UserRoleRelations.user_id == user_id)
        delete_result = (await self.db.execute(delete_stmt)).rowcount
        user_role_list = [
            UserRoleRelations(user_id=user_id, role_id=role_id) for role_id in role_ids
        ]
        if user_role_list:
            self.db.add_all(user_role_list)
        return delete_result

    async def name_list(self, name=None, status=True):
        """Project user IDs and names with status and name filters."""
        stmt = select(User.entity_id, User.name).where(User.status == status)
        if name is not None:
            stmt = stmt.where(User.name.like(f"%{name}%"))
        result = (await self.db.execute(stmt)).all()
        return [{"user_id": str(entity_id), "name": user_name} for entity_id, user_name in result]

    async def get_default_role_id(self, user_id: int) -> int:
        """Select the first role ID returned by the user-role relation query."""
        user_role_info = await self.user_role_relations(user_ids=[user_id])
        role_ids = user_role_info.get(user_id)
        if not role_ids:
            raise PermissionError("用户没有角色")
        return role_ids[0]

    async def get_summary_info(self, entity_id: int):
        """Project summary fields for an enabled user."""
        stmt = select(User.entity_id, User.name).where(
            User.entity_id == entity_id, User.status == 1
        )
        result = (await self.db.execute(stmt)).first()
        if result is None:
            raise NotFoundError(message=f"用户不存在或已禁用: id={entity_id}")
        return self._to_entity(result, UserSummaryVO)

    async def get_user_mobile_by_id(self, entity_id: int):
        """Project mobile info for an enabled user."""
        stmt = select(User.entity_id, User.name, User.mobile).where(
            User.entity_id == entity_id, User.status == 1
        )
        result = (await self.db.execute(stmt)).first()
        if result is None:
            raise NotFoundError(message=f"用户不存在或已禁用: id={entity_id}")
        return self._to_entity(result, UserMobileVO)

    async def get_user_by_mobile(self, mobile: str):
        """Project active user info by mobile number."""
        stmt = select(
            User.entity_id,
            User.name,
            User.gender,
            User.nick_name,
        ).where(and_(User.mobile == mobile, User.status != 2))
        row = (await self.db.execute(stmt)).first()
        if row is None:
            return None
        return self._to_entity(row, UserInfoVO)

    async def get_all_normal_users(self):
        """Project entity IDs for all non-deleted users."""
        stmt = select(User.entity_id).where(User.status != 2)
        result = await self.db.execute(stmt)
        return result.mappings().all()
