#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : role.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Role and role closure table ORM models
"""

from sqlalchemy import JSON, BigInteger, Column, Integer, String

from infrastructure.utils.admin_constants import (
    ADMIN_ROLE_CODE,
    ADMIN_ROLE_ID,
    ADMIN_ROLE_NAME,
)
from infrastructure.utils.database import Base

__all__ = ["ADMIN_ROLE_CODE", "ADMIN_ROLE_ID", "ADMIN_ROLE_NAME", "Role", "RoleClosure"]


class Role(Base):
    """Role ORM model."""

    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, autoincrement=True)
    entity_id = Column(BigInteger, unique=True, index=True, nullable=False, comment="实体id")
    code = Column(String(64), unique=True, nullable=False, comment="角色唯一编码")
    name = Column(String(50), unique=True, nullable=False, comment="角色名称")
    permissions = Column(JSON, comment="权限配置信息")


class RoleClosure(Base):
    """Role hierarchy closure table ORM model storing ancestor-descendant relationships.

    Attributes:
        __tablename__ (str): Database table name (`role_closure`).
        ancestor (Column): Ancestor role entity ID (composite primary key).
        descendant (Column): Descendant role entity ID (composite primary key).
        depth (Column): Hierarchy depth between ancestor and descendant roles.
    """

    __tablename__ = "role_closure"
    ancestor = Column(BigInteger, primary_key=True, comment="祖先角色ID(实体id)", default="1")
    descendant = Column(BigInteger, primary_key=True, comment="后代角色ID(实体id)")
    depth = Column(Integer, nullable=False)
