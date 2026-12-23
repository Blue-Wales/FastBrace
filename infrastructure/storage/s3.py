#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : s3.py
@Author  : Blue-Wales
@Date    : 2026-12-23
@Desc    : S3-compatible object storage provider (AWS S3, Cloudflare R2, MinIO, OSS S3)
"""

from loguru import logger

from infrastructure.core.error_handler import UploadFileError
from infrastructure.storage.base import BaseStorageProvider, build_file_url, build_object_key


class S3StorageProvider(BaseStorageProvider):
    """S3-compatible storage provider using lazy-imported boto3."""

    def _get_client(self):
        try:
            import boto3
        except ImportError as exc:
            raise UploadFileError(
                "boto3 is required when object_storage.provider='s3'. Install boto3 first."
            ) from exc
        return boto3.client(
            "s3",
            endpoint_url=self.config.endpoint or None,
            aws_access_key_id=self.config.access_key,
            aws_secret_access_key=self.config.secret_key,
            region_name=self.config.region,
        )

    def upload_file(
        self,
        file_streams: bytes,
        file_name: str,
        file_size: int,
        file_type: int,
        other_policy: dict | None = None,
    ) -> str:
        """Upload bytes to an S3-compatible bucket and return its public URL."""
        try:
            object_key = build_object_key(file_name, file_type, self.config.upload_path)
            client = self._get_client()
            client.put_object(
                Bucket=self.config.bucket_name,
                Key=object_key,
                Body=file_streams,
            )
            file_url = build_file_url(object_key, self.config.object_domain)
            logger.info("S3 file upload succeeded: {}", file_name)
            return file_url
        except UploadFileError:
            raise
        except Exception as e:
            logger.error("S3 file upload failed for {}: {}", file_name, e)
            raise UploadFileError(str(e))

    def upload_video(
        self,
        file_streams: bytes,
        file_name: str,
        file_size: int,
        file_type: int,
    ) -> str:
        """Upload a video file to an S3-compatible bucket."""
        return self.upload_file(file_streams, file_name, file_size, file_type)

    def batch_delete(self, keys: list[str]) -> None:
        """Delete multiple objects from an S3-compatible bucket."""
        if not keys:
            return
        try:
            client = self._get_client()
            client.delete_objects(
                Bucket=self.config.bucket_name,
                Delete={"Objects": [{"Key": key} for key in keys]},
            )
        except Exception as e:
            logger.error("S3 batch delete failed: {}", e)
