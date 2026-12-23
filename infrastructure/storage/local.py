#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : local.py
@Author  : Blue-Wales
@Date    : 2026-12-23
@Desc    : Zero-config local filesystem storage provider
"""

from pathlib import Path

from loguru import logger

from infrastructure.core.error_handler import UploadFileError
from infrastructure.storage.base import BaseStorageProvider, build_file_url, build_object_key


class LocalStorageProvider(BaseStorageProvider):
    """Store uploaded files on the local filesystem for zero-config quickstart and dev."""

    def upload_file(
        self,
        file_streams: bytes,
        file_name: str,
        file_size: int,
        file_type: int,
        other_policy: dict | None = None,
    ) -> str:
        """Persist bytes to the configured local_dir and return a URL."""
        try:
            object_key = build_object_key(file_name, file_type, self.config.upload_path)
            base_dir = Path(self.config.local_dir).resolve()
            target_path = (base_dir / object_key).resolve()
            if base_dir not in target_path.parents and target_path != base_dir:
                raise UploadFileError("Invalid upload target path")
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_bytes(file_streams)
            file_url = build_file_url(object_key, self.config.object_domain)
            logger.info("Local file upload succeeded: {}", target_path)
            return file_url
        except UploadFileError:
            raise
        except Exception as e:
            logger.error("Local file upload failed for {}: {}", file_name, e)
            raise UploadFileError(str(e))

    def upload_video(
        self,
        file_streams: bytes,
        file_name: str,
        file_size: int,
        file_type: int,
    ) -> str:
        """Persist a video file locally."""
        return self.upload_file(file_streams, file_name, file_size, file_type)

    def batch_delete(self, keys: list[str]) -> None:
        """Delete local files by relative object keys."""
        base_dir = Path(self.config.local_dir).resolve()
        for key in keys:
            target = (base_dir / key.lstrip("/")).resolve()
            if base_dir in target.parents and target.is_file():
                target.unlink(missing_ok=True)
