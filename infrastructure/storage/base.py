#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : base.py
@Author  : Blue-Wales
@Date    : 2026-12-23
@Desc    : Storage provider protocol and shared object-key helpers
"""

from pathlib import Path
from typing import Protocol
from urllib.parse import urljoin

from infrastructure.core.settings import ObjectStorage
from infrastructure.utils.id_generator import FileIDGenerator


def build_object_key(file_name: str, file_type: int, upload_path: str = "") -> str:
    """Build a normalized relative object key for a file upload."""
    extension = Path(file_name or "").suffix
    key_value = f"{FileIDGenerator()()}{extension}"
    typed_path = urljoin(f"{file_type}/", key_value)
    return urljoin(upload_path, typed_path).lstrip("/")


def build_file_url(object_key: str, object_domain: str) -> str:
    """Build a public access URL for a stored object key."""
    domain = (object_domain or "/uploads/").rstrip("/") + "/"
    return urljoin(domain, object_key.lstrip("/"))


class IStorageProvider(Protocol):
    """Pluggable object storage provider contract."""

    def upload_file(
        self,
        file_streams: bytes,
        file_name: str,
        file_size: int,
        file_type: int,
        other_policy: dict | None = None,
    ) -> str:
        """Upload a file and return its accessible URL."""
        ...

    def upload_video(
        self,
        file_streams: bytes,
        file_name: str,
        file_size: int,
        file_type: int,
    ) -> str:
        """Upload a video file and return its accessible URL."""
        ...

    def batch_delete(self, keys: list[str]) -> None:
        """Delete multiple objects by key."""
        ...


class BaseStorageProvider:
    """Shared base class holding storage settings."""

    def __init__(self, config: ObjectStorage) -> None:
        self.config = config
