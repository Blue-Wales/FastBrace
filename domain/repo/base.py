#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : base.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Base repository implementation
"""

from sqlalchemy.dialects.mysql import insert
from sqlalchemy.orm import Session


class BaseRepository:
    """Base repository implementation."""

    def __init__(self, db: Session | None = None):
        self.db = db

    def _to_entity(self, orm_obj, entity):
        """Convert an ORM query result into a domain entity via Pydantic model validation."""
        return entity.model_validate(orm_obj)

    def _to_model(self, model, entity):
        """Construct an ORM model from an entity, keeping only columns defined on the table."""
        parameters = {c.name for c in model.__table__.columns}
        return model(**entity.model_dump(include=parameters, exclude_none=True))

    def batch_upsert(self, model, data_list: list[dict], on_duplicate_key_list: list[str]):
        """Perform a batch upsert using MySQL ON DUPLICATE KEY UPDATE."""
        stmt = insert(model).values(data_list)
        on_duplicate_key_dict = {key: getattr(stmt.inserted, key) for key in on_duplicate_key_list}
        do_update_stmt = stmt.on_duplicate_key_update(**on_duplicate_key_dict)
        result = self.db.execute(do_update_stmt)
        return result.rowcount

    def flush(self) -> None:
        """Flush pending changes in the current session to the database without committing."""
        self.db.flush()
