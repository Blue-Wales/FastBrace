#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : user_app.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Async user application service
"""

from typing import Any, Protocol

from loguru import logger
from pydantic import BaseModel
from redis.exceptions import RedisError

from application.base import BaseApplicationService, IBaseApplicationService
from application.dto.common import ResponseListModel
from application.dto.user import (
    CurrentUserInfo,
    UserExtraInfoResponse,
    UserItemResponse,
)
from domain.entity.user import UserEntity
from domain.events.user_events import UserCreatedEvent
from domain.repo.interfaces.file import IFileRepository
from domain.repo.interfaces.role import IRoleRepository
from domain.repo.interfaces.user import IUserRepository
from domain.service.role_service import RoleService
from domain.service.user_service import UserService
from infrastructure.core.container import application_factory
from infrastructure.core.enum_var import BeanScope, FileType
from infrastructure.core.error_handler import (
    AuthorizationError,
    InvalidInputError,
    NotFoundError,
    PermissionDeniedError,
    StatusError,
)
from infrastructure.core.settings import app_settings
from infrastructure.events.event_bus_service import EventBusService
from infrastructure.utils.admin_constants import ADMIN_USER_ID
from infrastructure.utils.context import (
    get_current_token,
    get_current_user_id,
    get_username,
)
from infrastructure.utils.jwt_utils import (
    create_access_token_async,
    create_refresh_token_async,
)
from infrastructure.utils.oauth2_tools import (
    revoke_token_async,
    revoke_user_tokens_async,
    verify_token_async,
)
from infrastructure.utils.password_utils import (
    generate_random_password,
    hash_password_async,
    verify_password_async,
)


class IUserAppService(IBaseApplicationService, Protocol):
    """User application service protocol."""

    async def login(
        self, username: str, password_hash: str, user_repo: IUserRepository
    ) -> tuple[str, str]:
        """Authenticate a user and issue tokens."""
        ...

    async def refresh_token(self, refresh_token: str) -> tuple[str, int]:
        """Refresh an access token."""
        ...

    async def get_user_info(
        self,
        role_domain_service: RoleService,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
        file_repo: IFileRepository,
        user_id: int,
    ) -> dict[str, Any]:
        """Get detailed user information."""
        ...

    async def add_user(
        self,
        user_repo: IUserRepository,
        file_repo: IFileRepository,
        request_data: BaseModel,
    ) -> dict[str, Any]:
        """Create a new user."""
        ...

    async def delete_user(
        self,
        user_id: int,
        user_repo: IUserRepository,
        file_repo: IFileRepository,
    ):
        """Delete a user."""
        ...

    async def get_users(
        self,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
        role_domain_service: RoleService,
        user_domain_service: UserService,
        name: str | None = None,
        mobile: str | None = None,
        role_ids: list[int] | None = None,
        status: bool | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> dict[str, Any]:
        """List users with optional filters and pagination."""
        ...

    async def edit_user(
        self,
        user_id: int,
        user_repo: IUserRepository,
        file_repo: IFileRepository,
        request_data: BaseModel,
    ) -> dict[str, Any]:
        """Update user details."""
        ...

    async def get_current_user(
        self,
        role_domain_service: RoleService,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
        file_repo: IFileRepository,
    ) -> dict[str, Any]:
        """Get the current authenticated user's details."""
        ...

    async def update_current_user_profile(
        self,
        user_repo: IUserRepository,
        file_repo: IFileRepository,
        request_data: BaseModel,
    ) -> dict[str, Any]:
        """Update the current authenticated user's own profile and avatar."""
        ...

    async def change_user_status(
        self,
        user_repo: IUserRepository,
        request_data: BaseModel,
    ) -> dict[str, Any]:
        """Update user status."""
        ...

    async def change_user_password(
        self,
        user_id: int,
        user_repo: IUserRepository,
        request_data: BaseModel,
    ) -> dict[str, Any]:
        """Change a user's password."""
        ...

    async def change_current_user_password(
        self,
        user_repo: IUserRepository,
        request_data: BaseModel,
    ) -> dict[str, Any]:
        """Change the current user's password."""
        ...

    async def delete_refresh_token(self, user_id: int):
        """Delete a user's refresh token."""
        ...

    async def logout(self, refresh_token: str):
        """Log out the current user."""
        ...

    async def revoke_all_user_tokens(self, user_id: int):
        """Revoke all tokens for a user (e.g., when disabling or forcing sign-out)."""
        ...

    async def get_user_roles(self, username: str, user_repo: IUserRepository) -> list[int]:
        """Get role IDs assigned to a user."""
        ...

    async def switch_user_role(
        self,
        new_role_id: int,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
    ) -> tuple[str, int]:
        """Switch the current user's active role."""
        ...

    async def login_with_role(
        self,
        username: str,
        password_hash: str,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
        role_id: int | None = None,
    ) -> tuple[str, str]:
        """Authenticate a user with role selection."""
        ...


@application_factory.autowire("user_app_service", scope=BeanScope.PROTOTYPE.value)
class UserAppService(BaseApplicationService):
    """Async user application service."""

    async def login(
        self, username: str, password_hash: str, user_repo: IUserRepository
    ) -> tuple[str, str]:
        """Authenticate a user and issue tokens."""
        user: UserEntity | None = await user_repo.get_by_username(username)
        if not user:
            raise NotFoundError("用户不存在")
        if not user.status:
            raise StatusError("用户已禁用")
        if not await verify_password_async(password_hash, user.password_hash):
            raise InvalidInputError("密码错误")
        payload = {
            "sub": str(user.entity_id),
            "user_name": user.name,
        }
        access_token = await create_access_token_async(
            payload,
            redis_client=self.redis_client,
        )
        refresh_token = await create_refresh_token_async(
            payload,
            redis_client=self.redis_client,
        )
        return access_token, refresh_token

    async def login_with_role(
        self,
        username: str,
        password_hash: str,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
        role_id: int | None = None,
    ) -> tuple[str, str]:
        """Authenticate a user with role selection."""
        user: UserEntity | None = await user_repo.get_by_username(username)
        if not user:
            raise NotFoundError("用户不存在")
        if not user.status:
            raise StatusError("用户已禁用")
        if not await verify_password_async(password_hash, user.password_hash):
            raise InvalidInputError("密码错误")

        if not role_id:
            role_id = await user_repo.get_default_role_id(user.entity_id)
        elif not await user_repo.has_role(user.entity_id, role_id):
            raise PermissionDeniedError("用户没有该角色权限，请选择其他角色")

        role_permissions = await role_repo.get_by_id(role_id)
        if not role_permissions:
            raise NotFoundError("角色不存在")

        payload = {
            "sub": str(user.entity_id),
            "user_name": user.name,
            "role_id": role_id,
            "permissions": role_permissions.permissions,
        }
        access_token = await create_access_token_async(
            payload,
            redis_client=self.redis_client,
        )
        refresh_token = await create_refresh_token_async(
            payload,
            redis_client=self.redis_client,
        )
        return access_token, refresh_token

    async def switch_user_role(
        self,
        new_role_id: int,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
    ) -> tuple[str, int]:
        """Switch the current user's active role."""
        user_id = get_current_user_id()
        user = await user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("用户不存在")

        if not await user_repo.has_role(user_id, new_role_id):
            raise PermissionDeniedError("用户没有该角色权限")

        role_permissions = await role_repo.get_by_id(new_role_id)
        if not role_permissions:
            raise NotFoundError("角色不存在")

        token_data = {
            "sub": str(user.entity_id),
            "user_name": user.name,
            "role_id": new_role_id,
            "permissions": role_permissions.permissions,
        }
        token = await create_access_token_async(data=token_data, redis_client=self.redis_client)
        expires_in = int(app_settings.jwt.expire_time)
        return token, expires_in

    async def get_user_roles(self, username: str, user_repo: IUserRepository) -> list[int]:
        """Get role IDs assigned to a user."""
        user = await user_repo.get_by_username(username)
        if not user:
            raise NotFoundError("用户不存在")

        user_roles = await user_repo.user_role_relations(user_ids=[user.entity_id])
        return user_roles.get(user.entity_id, [])

    async def refresh_token(self, refresh_token: str) -> tuple[str, int]:
        """Refresh an access token."""
        payload = await verify_token_async(refresh_token, redis_client=self.redis_client)
        access_token = await create_access_token_async(payload, redis_client=self.redis_client)
        return access_token, app_settings.jwt.expire_time

    async def get_user_info(
        self,
        role_domain_service: RoleService,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
        file_repo: IFileRepository,
        user_id: int,
    ):
        """Get complete user details including roles and attachments."""
        role_info = await role_domain_service.get_role_info(role_repo=role_repo)

        user_entity = await user_repo.get_by_id(user_id)
        user_role_map = await user_repo.user_role_relations(user_ids=[user_id])
        file_vo_list = await file_repo.get(
            master_id=user_entity.entity_id, file_types=user_entity.get_file_type_list()
        )

        user_entity.add_roles_info(user_role_map.get(user_entity.entity_id, []), role_info)
        user_entity.add_attachments(file_vo_list)
        data = await self.generate_response(user_entity, UserExtraInfoResponse)
        return data.model_dump()

    async def add_user(
        self,
        user_repo: IUserRepository,
        file_repo: IFileRepository,
        request_data: BaseModel,
    ):
        """Create a new user."""
        plain_password = request_data.password or generate_random_password()
        if not request_data.password:
            request_data.password = plain_password

        user_entity = UserEntity(
            **request_data.model_dump(
                include={
                    "entity_id",
                    "name",
                    "username",
                    "password",
                    "email",
                    "mobile",
                    "gender",
                    "nick_name",
                    "update_time",
                    "status",
                    "personal_avatar",
                    "personal_photo",
                    "personal_qr_code",
                },
                exclude_none=True,
            ),
            last_operator=get_username() or "",
        )

        await user_repo.add(user_entity)

        role_ids = request_data.roles
        if len(role_ids) != 0:
            await user_repo.update_related_roles(user_entity.entity_id, role_ids)

        file_vo_list = user_entity.get_file_vo_list()
        if len(file_vo_list) != 0:
            await file_repo.save(file_vo_list)

        await user_repo.flush()

        user_created_event = UserCreatedEvent(
            event_data={
                "user_id": user_entity.entity_id,
                "username": user_entity.username,
                "email": request_data.email,
                "name": user_entity.name,
                "plain_password": plain_password,
                "company_name": app_settings.email.company_name,
                "login_url": app_settings.login_url,
            },
        )
        EventBusService.get_instance().publish_async(user_created_event)

        data = await self.generate_response(data=str(user_entity.entity_id))
        return data.model_dump()

    async def delete_user(
        self,
        user_id: int,
        user_repo: IUserRepository,
        file_repo: IFileRepository,
    ):
        """Delete a user."""
        if user_id == ADMIN_USER_ID:
            raise PermissionDeniedError("超级管理员用户无法删除或编辑")

        await user_repo.update_related_roles(user_id, [])
        user = await user_repo.get_by_id(user_id)
        file_vo_list = user.get_file_vo_list()
        file_vo_empty_list = user.get_file_vo_empty_list()

        await file_repo.delete(file_vo_list + file_vo_empty_list)
        await user_repo.delete(user_id)
        await self.revoke_all_user_tokens(user_id)
        await user_repo.flush()

        response = await self.generate_response(data=str(user_id))
        return response.model_dump()

    async def get_users(
        self,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
        role_domain_service: RoleService,
        user_domain_service: UserService,
        name: str | None = None,
        mobile: str | None = None,
        role_ids: list[int] | None = None,
        status: bool | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> dict[str, Any]:
        """List users with optional filters and pagination."""
        role_ids = role_ids or []
        role_info_dict = await role_domain_service.get_role_info(role_repo=role_repo)
        relation_user_id_list = await role_domain_service.get_relation_users(
            role_repo=role_repo, role_ids=role_ids
        )
        if len(role_ids) != 0 and len(relation_user_id_list) == 0:
            result = await self.generate_page_response(
                page=page or 1,
                page_size=page_size or 10,
                total=0,
                items=[],
                item_class=UserItemResponse,
            )
            return result.model_dump()

        users, total = await user_domain_service.get_users(
            user_repo=user_repo,
            name=name,
            mobile=mobile,
            user_id_list=relation_user_id_list,
            role_info=role_info_dict,
            status=status,
            page=page,
            page_size=page_size,
        )
        result = await self.generate_page_response(
            page=page,
            page_size=page_size,
            total=total,
            items=users,
            item_class=UserItemResponse,
        )
        return result.model_dump()

    async def edit_user(
        self,
        user_id: int,
        user_repo: IUserRepository,
        file_repo: IFileRepository,
        request_data: BaseModel,
    ):
        """Update user details."""
        if user_id == ADMIN_USER_ID:
            raise PermissionDeniedError("超级管理员用户无法删除或编辑")

        user_entity = UserEntity(
            **request_data.model_dump(
                include={
                    "nick_name",
                    "personal_qr_code",
                    "personal_avatar",
                    "personal_photo",
                    "update_time",
                    "status",
                    "name",
                    "mobile",
                    "username",
                    "gender",
                    "email",
                },
                exclude_none=True,
            ),
            entity_id=user_id,
            last_operator=get_username() or "",
        )

        file_vo_list = user_entity.get_file_vo_list()
        file_vo_empty_list = user_entity.get_file_vo_empty_list()
        await file_repo.delete(pair_list=file_vo_empty_list + file_vo_list)
        if len(file_vo_list) != 0:
            await file_repo.save(file_vo_list)

        if request_data.roles is not None:
            await user_repo.update_related_roles(user_entity.entity_id, request_data.roles)

        await user_repo.save(user_entity)

        data = await self.generate_response(data=str(user_entity.entity_id))
        return data.model_dump()

    async def get_current_user(
        self,
        role_domain_service: RoleService,
        user_repo: IUserRepository,
        role_repo: IRoleRepository,
        file_repo: IFileRepository,
    ):
        """Get complete details for the current authenticated user, including roles and attachments."""
        user_id = get_current_user_id()
        if user_id is None:
            raise AuthorizationError("未获取到当前登录用户")

        role_info = await role_domain_service.get_role_info(role_repo=role_repo)

        user_entity: UserEntity = await user_repo.get_by_id(user_id)
        user_role_map = await user_repo.user_role_relations(user_ids=[user_id])
        file_vo_list = await file_repo.get(
            master_id=user_entity.entity_id, file_types=user_entity.get_file_type_list()
        )

        user_entity.add_roles_info(user_role_map.get(user_entity.entity_id, []), role_info)
        user_entity.add_attachments(file_vo_list)
        data = await self.generate_response(user_entity, CurrentUserInfo)
        return data.model_dump()

    async def update_current_user_profile(
        self,
        user_repo: IUserRepository,
        file_repo: IFileRepository,
        request_data: BaseModel,
    ) -> dict[str, Any]:
        """Update the authenticated user's own profile fields and avatar."""
        user_id = get_current_user_id()
        if user_id is None:
            raise AuthorizationError("未获取到当前登录用户")

        profile_payload = request_data.model_dump(
            include={"nick_name", "mobile", "email", "gender", "update_time"},
            exclude_none=True,
        )
        if profile_payload:
            user_entity = UserEntity(
                **profile_payload,
                entity_id=user_id,
                last_operator=get_username() or "",
            )
            await user_repo.save(user_entity)

        personal_avatar = getattr(request_data, "personal_avatar", None)
        if personal_avatar is not None:
            await file_repo.delete(
                pair_list=[
                    {
                        "master_id": user_id,
                        "file_type": FileType.personal_avatar.value,
                    }
                ]
            )
            if len(personal_avatar) > 0:
                await file_repo.save(
                    [
                        {
                            "master_id": user_id,
                            "file_type": FileType.personal_avatar.value,
                            "file_name": item.file_name,
                            "file_path": item.file_path,
                            "extra_info": item.extra_info,
                        }
                        for item in personal_avatar
                    ]
                )

        data = await self.generate_response(data=str(user_id))
        return data.model_dump()

    async def get_user_name_list(
        self, user_repo: IUserRepository, name: str | None = None
    ) -> dict[str, Any]:
        """Get a list of user names."""
        user_name_list = await user_repo.name_list(name=name)
        data = ResponseListModel(data=user_name_list)
        return data.model_dump()

    async def logout(self, refresh_token: str):
        """Log out the current user and revoke tokens asynchronously."""
        token = get_current_token()
        if not self.redis_client:
            logger.warning("Redis client is not initialized")
            return

        try:
            await self.redis_client.ping()
        except (RedisError, OSError, TimeoutError) as err:
            logger.warning(
                f"Redis unavailable during logout; skipping token blacklist: "
                f"{type(err).__name__}: {err}"
            )
            return

        token_revoked = await revoke_token_async(token, self.redis_client)
        refresh_token_revoked = await revoke_token_async(refresh_token, self.redis_client)
        logger.debug(
            f"User logged out: access_token_revoked={token_revoked}, "
            f"refresh_token_revoked={refresh_token_revoked}"
        )

    async def revoke_all_user_tokens(self, user_id: int):
        """Revoke all tokens for a user asynchronously."""
        if not self.redis_client:
            logger.warning("Redis client is not initialized")
            return
        await revoke_user_tokens_async(str(user_id), self.redis_client)

    async def change_user_status(
        self,
        user_repo: IUserRepository,
        request_data: BaseModel,
    ) -> dict[str, Any]:
        """Update user status."""
        if ADMIN_USER_ID in request_data.entity_id_list:
            raise PermissionDeniedError("超级管理员用户无法禁用")

        result = await user_repo.change_status(
            request_data.entity_id_list, request_data.status, get_username() or ""
        )

        if not request_data.status:
            for user_id in request_data.entity_id_list:
                await self.revoke_all_user_tokens(user_id)

        data = await self.generate_response(data=result)
        return data.model_dump()

    async def change_user_password(
        self,
        user_id: int,
        user_repo: IUserRepository,
        request_data: BaseModel,
    ) -> dict[str, Any]:
        """Change a user's password."""
        user_entity: UserEntity = await user_repo.get_by_id(user_id)
        if not user_entity:
            raise NotFoundError("用户不存在")
        if user_entity.password_hash and not await verify_password_async(
            request_data.old_password, user_entity.password_hash
        ):
            raise InvalidInputError("旧密码错误")
        if request_data.password != request_data.password_confirm:
            raise InvalidInputError("两次输入的密码不一致")

        password_hash = await hash_password_async(request_data.password)
        user_entity_update = UserEntity(
            password_hash=password_hash,
            entity_id=user_id,
        )
        await user_repo.save(user_entity_update)
        await self.revoke_all_user_tokens(user_id)
        await user_repo.flush()

        data = await self.generate_response(data=str(user_id))
        return data.model_dump()

    async def change_current_user_password(
        self,
        user_repo: IUserRepository,
        request_data: BaseModel,
    ) -> dict[str, Any]:
        """Change the current user's password."""
        return await self.change_user_password(
            user_id=get_current_user_id(),
            user_repo=user_repo,
            request_data=request_data,
        )

    @staticmethod
    def get_refresh_token_key(user_id: int) -> str:
        """Build the Redis key for a user's refresh token."""
        return f"refresh_token:{user_id}"
