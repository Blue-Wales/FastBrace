#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : file.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : File attachment repository protocol interface
"""

from typing import Protocol

from domain.repo.interfaces.base import IBaseRepository
from domain.value_object.file_vo import FileVO


class IFileRepository(IBaseRepository, Protocol):
    """Persistence contract for file resource associations.

    Files are linked to domain entities via `master_id + file_type`. This
    repository only manages database associations and does not upload or delete
    objects in object storage.
    """

    async def save(self, file_vo_list: list[dict]) -> None:
        """Bulk save file associations already converted to persistence mappings.

        Args:
            file_vo_list: List of column mappings ready to insert into the file model.

        Notes:
            Callers should populate `master_id` and `file_type` on each entry beforehand.
        """
        ...

    async def get(self, master_id: int, file_types: list[int] | None = None) -> list[FileVO]:
        """Query files associated with a single domain entity.

        Args:
            master_id: Domain entity ID.
            file_types: Optional list of file types to filter by.

        Returns:
            List of matching file value objects.
        """
        ...

    async def get_multiple(
        self, master_ids: list[int], file_types: list[int] | None = None
    ) -> list[FileVO]:
        """Batch query files associated with multiple domain entities.

        Args:
            master_ids: List of domain entity IDs.
            file_types: Optional list of file types to filter by.

        Returns:
            All matching file value objects; callers may group them by `master_id`.
        """
        ...

    async def delete(self, pair_list: list[dict]) -> int:
        """Batch delete file associations for specified entity and file type pairs.

        Args:
            pair_list: List of mappings containing `master_id` and `file_type`.

        Returns:
            Number of deleted database records; returns `0` if the list is empty.

        Notes:
            This operation does not delete files from object storage.
        """
        ...
