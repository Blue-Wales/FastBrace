#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : file_repo.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Async SQLAlchemy 2.0 file repository implementation
"""

from sqlalchemy import delete, insert, select, tuple_

from domain.repo.base import BaseRepository
from domain.value_object.file_vo import FileVO
from infrastructure.core.container import repository_factory
from infrastructure.core.enum_var import BeanScope
from infrastructure.models.file import File


@repository_factory.autowire("file_repo", scope=BeanScope.PROTOTYPE.value)
class FileRepository(BaseRepository):
    """Async SQLAlchemy 2.0 file repository implementation."""

    async def save(self, file_vo_list: list[dict]):
        """Bulk insert file associations using SQLAlchemy 2.0 insert."""
        if not file_vo_list:
            return None
        return await self.db.execute(insert(File), file_vo_list)

    async def get(self, master_id: int, file_types: list[int] | None = None):
        """Query file associations by master entity ID and optional file types."""
        stmt = select(File).where(File.master_id == master_id)
        if file_types:
            stmt = stmt.where(File.file_type.in_(file_types))
        file_objs = (await self.db.execute(stmt)).scalars().all()
        return [self._to_entity(file_obj, FileVO) for file_obj in file_objs]

    async def get_multiple(self, master_ids: list[int], file_types: list[int] | None = None):
        """Batch query file associations for multiple master entity IDs."""
        if not master_ids:
            return []
        stmt = select(File).where(File.master_id.in_(master_ids))
        if file_types:
            stmt = stmt.where(File.file_type.in_(file_types))
        file_objs = (await self.db.execute(stmt)).scalars().all()
        return [self._to_entity(file_obj, FileVO) for file_obj in file_objs]

    async def delete(self, pair_list: list[dict]):
        """Batch delete file associations matching composite (master_id, file_type) pairs."""
        pairs = [(pair["master_id"], pair["file_type"]) for pair in pair_list]
        if not pairs:
            return 0
        stmt = delete(File).where(tuple_(File.master_id, File.file_type).in_(pairs))
        result = await self.db.execute(stmt)
        return result.rowcount
