#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : __init__.py
@Author  : Blue-Wales
@Date    : 2026-12-23
@Desc    : Pluggable storage provider factory (local, s3, aliyun_oss)
"""

from infrastructure.core.settings import ObjectStorage, app_settings
from infrastructure.storage.aliyun_oss import AliyunOSSStorageProvider
from infrastructure.storage.base import IStorageProvider
from infrastructure.storage.local import LocalStorageProvider
from infrastructure.storage.s3 import S3StorageProvider


def get_storage_provider(config: ObjectStorage | None = None) -> IStorageProvider:
    """Resolve and instantiate the configured storage provider."""
    storage_cfg = config or app_settings.object_storage
    provider = getattr(storage_cfg, "provider", "aliyun_oss")
    if provider == "local":
        return LocalStorageProvider(storage_cfg)
    if provider == "s3":
        return S3StorageProvider(storage_cfg)
    return AliyunOSSStorageProvider(storage_cfg)


__all__ = [
    "AliyunOSSStorageProvider",
    "IStorageProvider",
    "LocalStorageProvider",
    "S3StorageProvider",
    "get_storage_provider",
]
