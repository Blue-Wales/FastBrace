#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : base.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Async SQLAlchemy 2.0 base repository implementation
"""

from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession


class BaseRepository:
    """Base async repository implementation backed by SQLAlchemy 2.0 AsyncSession."""

    def __init__(self, db: AsyncSession | None = None):
        self.db = db

    def _to_entity(self, orm_obj, entity):
        """Convert an ORM object or row into a domain entity via Pydantic validation."""
        return entity.model_validate(orm_obj)

    def _to_model(self, model, entity):
        """Construct an ORM model from an entity, keeping only columns defined on the table."""
        parameters = {c.name for c in model.__table__.columns}
        return model(**entity.model_dump(include=parameters, exclude_none=True))

    async def batch_upsert(
        self,
        model,
        data_list: list[dict],
        on_duplicate_key_list: list[str],
        conflict_columns: list[str] | None = None,
    ) -> int:
        """Perform a dialect-aware batch upsert."""
        if not data_list:
            return 0

        bind = self.db.get_bind()
        dialect_name = bind.dialect.name if bind is not None else "mysql"

        if dialect_name == "mysql":
            stmt = mysql_insert(model).values(data_list)
            update_cols = {key: getattr(stmt.inserted, key) for key in on_duplicate_key_list}
            do_update_stmt = stmt.on_duplicate_key_update(**update_cols)
            result = await self.db.execute(do_update_stmt)
            return result.rowcount

        index_elements = conflict_columns or [col.name for col in model.__table__.primary_key]
        if dialect_name == "sqlite":
            stmt = sqlite_insert(model).values(data_list)
        else:
            stmt = pg_insert(model).values(data_list)
        update_cols = {key: getattr(stmt.excluded, key) for key in on_duplicate_key_list}
        do_update_stmt = stmt.on_conflict_do_update(
            index_elements=index_elements,
            set_=update_cols,
        )
        result = await self.db.execute(do_update_stmt)
        return result.rowcount

    async def flush(self) -> None:
        """Flush pending changes in the current async session without committing."""
        await self.db.flush()
