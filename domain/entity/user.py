#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : user.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : User domain entity
"""

from datetime import datetime
from typing import Any

from pydantic import ConfigDict, Field, computed_field, model_validator

from domain.entity.base import Entity
from domain.entity.role import RoleEntity
from infrastructure.core.error_handler import PermissionDeniedError
from infrastructure.utils.admin_constants import ADMIN_USER_ID, ADMIN_USERNAME
from infrastructure.utils.password_utils import hash_password


class UserEntity(Entity):
    """User domain entity."""

    model_config = ConfigDict(from_attributes=True)
    name: str | None = Field(title="姓名", default=None)
    username: str | None = Field(title="用户名", default=None)
    password: str | None = Field(title="密码", default=None)
    password_hash: str | None = Field(title="密码hash", default=None)
    mobile: str | None = Field(title="手机号", default=None)
    gender: int | None = Field(title="性别(2：女，1：男, 0: 未定义)", default=None)
    email: str | None = Field(title="邮箱", default=None)
    personal_avatar: list[dict[str, Any]] | None = Field(title="头像", default_factory=list)
    thumb_avatar: list[dict[str, Any]] | None = Field(title="缩略头像", default_factory=list)
    personal_qr_code: list[dict[str, Any]] | None = Field(title="二维码", default_factory=list)
    status: bool | None = Field(title="状态（启用/停用）", default=None)
    nick_name: str | None = Field(title="昵称", default=None)
    update_time: datetime | None = Field(title="修改时间", default=None)
    create_time: datetime | None = Field(title="创建时间", default=None)
    roles: list[RoleEntity] = Field(title="角色列表", default_factory=list)
    personal_photo: list[dict[str, Any]] | None = Field(title="个人照片", default_factory=list)
    last_operator: str | None = Field(title="最后操作人", default=None)
    current_role_id: int | None = Field(title="当前选择的角色ID", default=None)

    @model_validator(mode="before")
    @classmethod
    def process_password(cls, values):
        """Hash plaintext password before validation."""
        if isinstance(values, dict):
            password = values.get("password")
            if password and isinstance(password, str):
                # Generate password hash
                values["password_hash"] = hash_password(password)

        return values

    def add_roles_info(self, role_id_list, role_info):
        """Attach role entities matching the given role IDs."""
        # Initialize roles list if None
        if self.roles is None:
            self.roles = []

        for role_id in role_id_list:
            role_entity = role_info.get(role_id)
            if role_entity:
                self.roles.append(role_entity)

    def permission_check(self):
        if self.entity_id == ADMIN_USER_ID or self.username == ADMIN_USERNAME:
            raise PermissionDeniedError(message="超级管理员用户无法删除或编辑")

    @computed_field
    @property
    def permissions(self) -> dict[str, list[int]]:
        """Compute effective permissions for the current role, or union across all roles."""
        if not self.roles:
            return {}

        if self.current_role_id:
            # Return permissions for the selected role
            for role in self.roles:
                if role.entity_id == self.current_role_id:
                    return role.permissions or {}
            return {}
        # Merge permissions across all roles
        all_permissions: dict[str, list[int]] = {}
        for role in self.roles:
            if role.permissions:
                for perm_key, perm_levels in role.permissions.items():
                    levels = perm_levels if isinstance(perm_levels, list) else [perm_levels]
                    if perm_key in all_permissions:
                        all_permissions[perm_key] = sorted(
                            set(all_permissions[perm_key]) | set(levels)
                        )
                    else:
                        all_permissions[perm_key] = sorted(set(levels))
        return all_permissions

    @computed_field
    @property
    def current_role(self) -> RoleEntity | None:
        """Return the currently selected role entity, if any."""
        if not self.current_role_id or not self.roles:
            return None

        for role in self.roles:
            if role.entity_id == self.current_role_id:
                return role
        return None

    def has_permission(self, permission_name: str, required_level: int = 1) -> bool:
        """Check whether the user has at least the required level for a permission."""
        user_permissions = self.permissions
        user_levels = user_permissions.get(permission_name, [])
        return required_level in user_levels or (
            bool(user_levels) and max(user_levels) >= required_level
        )

    def has_role(self, role_id: int) -> bool:
        """Check whether the user is assigned the specified role."""
        if not self.roles:
            return False
        return any(role.entity_id == role_id for role in self.roles)

    def set_current_role(self, role_id: int) -> bool:
        """Set the active role if it belongs to the user."""
        if self.has_role(role_id):
            self.current_role_id = role_id
            return True
        return False
