#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : dependencies.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Typed FastAPI dependency injection providers for repositories, domain services, and application services
"""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from application.file_app import FileApplicationService
from application.permission_app import PermissionApplicationService
from application.role_app import RoleApplicationService
from application.user_app import UserAppService
from domain.repo.interfaces.file import IFileRepository
from domain.repo.interfaces.permission_resource import IPermissionResourceRepository
from domain.repo.interfaces.role import IRoleRepository
from domain.repo.interfaces.user import IUserRepository
from domain.service.interfaces.permission import IPermissionService
from domain.service.role_service import RoleService
from domain.service.user_service import UserService
from infrastructure.core.container import (
    application_factory,
    domain_service_factory,
    repository_factory,
)
from infrastructure.utils.database import get_db


def get_user_repo(db: Annotated[AsyncSession, Depends(get_db)]) -> IUserRepository:
    """Provide a request-scoped async user repository."""
    return repository_factory.get_bean("user_repo", db=db)


def get_role_repo(db: Annotated[AsyncSession, Depends(get_db)]) -> IRoleRepository:
    """Provide a request-scoped async role repository."""
    return repository_factory.get_bean("role_repo", db=db)


def get_file_repo(db: Annotated[AsyncSession, Depends(get_db)]) -> IFileRepository:
    """Provide a request-scoped async file repository."""
    return repository_factory.get_bean("file_repo", db=db)


def get_permission_repo(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> IPermissionResourceRepository:
    """Provide a request-scoped async permission resource repository."""
    return repository_factory.get_bean("permission_resource_repo", db=db)


def get_user_domain_service() -> UserService:
    """Provide a user domain service instance."""
    return domain_service_factory.get_bean("user_domain_service")


def get_role_domain_service() -> RoleService:
    """Provide a role domain service instance."""
    return domain_service_factory.get_bean("role_domain_service")


def get_permission_service(
    permission_repo: Annotated[IPermissionResourceRepository, Depends(get_permission_repo)],
    role_repo: Annotated[IRoleRepository, Depends(get_role_repo)],
) -> IPermissionService:
    """Provide a permission domain service instance."""
    return domain_service_factory.get_bean(
        "permission_service",
        permission_repo=permission_repo,
        role_repo=role_repo,
    )


def get_user_app_service(db: Annotated[AsyncSession, Depends(get_db)]) -> UserAppService:
    """Provide a request-scoped user application service."""
    return application_factory.get_bean("user_app_service", db=db)


def get_role_app_service(db: Annotated[AsyncSession, Depends(get_db)]) -> RoleApplicationService:
    """Provide a request-scoped role application service."""
    return application_factory.get_bean("role_app_service", db=db)


def get_permission_app_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PermissionApplicationService:
    """Provide a request-scoped permission application service."""
    return application_factory.get_bean("permission_app_service", db=db)


def get_file_app_service(db: Annotated[AsyncSession, Depends(get_db)]) -> FileApplicationService:
    """Provide a request-scoped file application service."""
    return application_factory.get_bean("file_app_service", db=db)
