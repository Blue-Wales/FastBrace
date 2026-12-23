#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : base.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Base repository protocol interface
"""

from typing import Protocol


class IBaseRepository(Protocol):
    """Base persistence contract shared by all repositories.

    Domain repositories can inherit this Protocol for common batch write
    capabilities. Concrete database dialects, transaction commits, and
    exception translation are handled by the implementation layer.
    """

    async def batch_upsert(
        self, model, data_list: list[dict], on_duplicate_key_list: list[str]
    ) -> int:
        """Batch insert records, updating specified columns on unique key conflicts.

        Args:
            model: Target persistence model class.
            data_list: List of column mappings to insert. Empty list handling is defined by the implementation.
            on_duplicate_key_list: Column names to update with new values on unique key conflict.

        Returns:
            Number of affected rows reported by the database.

        Raises:
            SQLAlchemyError: Raised if the underlying database execution fails and is not translated.

        Notes:
            This method only executes the write and does not commit the transaction.
        """
        ...

    async def flush(self) -> None:
        """Flush pending changes in the current session to the database without committing."""
        ...
