#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : oss_file_tools.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Facade delegating file uploads and deletions to the configured storage provider
"""

from infrastructure.storage import get_storage_provider


def upload_file(
    file_streams: bytes,
    file_name: str,
    file_size: int,
    file_type: int,
    other_policy: dict | None = None,
) -> str:
    """Upload a file via the configured storage provider (local, s3, or aliyun_oss)."""
    return get_storage_provider().upload_file(
        file_streams=file_streams,
        file_name=file_name,
        file_size=file_size,
        file_type=file_type,
        other_policy=other_policy,
    )


def upload_video(
    file_streams: bytes,
    file_name: str,
    file_size: int,
    file_type: int,
) -> str:
    """Upload a video file via the configured storage provider."""
    return get_storage_provider().upload_video(
        file_streams=file_streams,
        file_name=file_name,
        file_size=file_size,
        file_type=file_type,
    )


def batch_delete(keys: list[str]) -> None:
    """Batch-delete objects via the configured storage provider."""
    get_storage_provider().batch_delete(keys)
