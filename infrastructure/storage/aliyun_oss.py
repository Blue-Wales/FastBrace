#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : aliyun_oss.py
@Author  : Blue-Wales
@Date    : 2026-12-23
@Desc    : Aliyun OSS storage provider implementation
"""

import oss2
from loguru import logger

from infrastructure.core.error_handler import UploadFileError
from infrastructure.storage.base import BaseStorageProvider, build_file_url, build_object_key


class AliyunOSSStorageProvider(BaseStorageProvider):
    """Aliyun OSS storage provider backed by oss2."""

    def _get_bucket(self) -> oss2.Bucket:
        auth = oss2.Auth(self.config.access_key, self.config.secret_key)
        return oss2.Bucket(auth, self.config.endpoint, self.config.bucket_name)

    def upload_file(
        self,
        file_streams: bytes,
        file_name: str,
        file_size: int,
        file_type: int,
        other_policy: dict | None = None,
    ) -> str:
        """Upload a file to Aliyun OSS and return its URL."""
        try:
            object_key = build_object_key(file_name, file_type, self.config.upload_path)
            result = self._get_bucket().put_object(object_key, file_streams)
            if result.status == 200:
                file_path = build_file_url(object_key, self.config.object_domain)
                logger.info("file: {} upload success", file_name)
                return file_path
            logger.error("file: {} upload failed, status: {}", file_name, result.status)
            raise UploadFileError(message=f"OSS 上传失败，状态码: {result.status}")
        except UploadFileError:
            raise
        except Exception as e:
            logger.error("file: {} upload failed message {}", file_name, e)
            raise UploadFileError(str(e))

    def upload_video(
        self,
        file_streams: bytes,
        file_name: str,
        file_size: int,
        file_type: int,
    ) -> str:
        """Upload a video file to Aliyun OSS."""
        file_path = self.upload_file(file_streams, file_name, file_size, file_type)
        if not file_path:
            raise UploadFileError("OSS 视频上传失败")
        return file_path

    def batch_delete(self, keys: list[str]) -> None:
        """Batch-delete objects from Aliyun OSS."""
        if not keys:
            return
        try:
            result = self._get_bucket().batch_delete_objects(keys)
            if result.status == 200:
                logger.info("keys: [{}] delete success", ",".join(keys))
            else:
                logger.error(
                    "keys: [{}] delete failed, status: {}", ",".join(keys), result.status
                )
        except Exception as e:
            logger.error("keys: [{}] delete failed message {}", ",".join(keys), e)
