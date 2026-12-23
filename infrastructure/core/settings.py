#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : settings.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Application settings management
"""

import os
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, RootModel, model_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)


class JWTSettings(BaseModel):
    """JWT authentication settings."""

    secret_key: str
    algorithm: str
    expire_time: int
    refresh_expire_time: int


class RedisDB(BaseModel):
    """Redis connection settings."""

    host: str = "127.0.0.1"
    port: int = 6379
    password: str = ""
    backend: Literal["redis", "memory"] = "redis"


class Database(BaseModel):
    """Database connection settings."""

    drivername: str
    host: str = ""
    port: int = 0
    username: str = ""
    password: str = ""
    database: str


class ObjectStorage(BaseModel):
    """Object storage settings for file uploads."""

    provider: Literal["aliyun_oss", "local", "s3"] = "aliyun_oss"
    access_key: str = ""
    secret_key: str = ""
    endpoint: str = ""
    bucket_name: str = ""
    object_domain: str = ""
    watermark_template: str = ""
    upload_path: str = ""
    local_dir: str = "./uploads"
    region: str = "us-east-1"


class RSASettings(BaseModel):
    """RSA encryption settings for secure transport."""

    private_key: str
    key_size: int = 2048
    enabled: bool = True


class LogSettings(BaseModel):
    """Logging settings."""

    log_dir: str
    log_name: str
    debug: bool = False
    log_rotation: str = "200 MB"
    log_retention: int = 5
    error_log_rotation: str = "100 MB"
    error_log_retention: int = 3
    use_async_logging: bool = False


class EmailSettings(BaseModel):
    """SMTP email service settings."""

    smtp_server: str
    smtp_port: int
    username: str
    password: str
    use_tls: bool = True
    sender_name: str = "FastBrace"
    company_name: str = "FastBrace"


class CeleryBeatConfig(BaseModel):
    """Celery Beat scheduler settings."""

    scheduler: str
    beat_max_loop_interval: int
    beat_sync_every: int
    key_prefix: str
    module_path: str


class CeleryConfig(BaseModel):
    """Celery task queue settings."""

    broker_url: str = "redis://:{redis_password}@{redis_host}:{redis_port}/2"
    result_backend: str = "redis://:{redis_password}@{redis_host}:{redis_port}/3"
    result_expires: int = 60 * 60 * 24
    task_serializer: str = "json"
    accept_content: list[str] = ["json"]
    result_serializer: str = "json"
    enable_utc: bool = False
    timezone: str = "Asia/Shanghai"
    task_track_started: bool = True
    task_publish_retry: bool = True
    task_publish_retry_policy: dict[str, Any] = {
        "max_retries": 3,
        "interval_start": 0,
        "interval_step": 0.5,
        "interval_max": 3.0,
    }
    beat: CeleryBeatConfig


class EventBusSettings(BaseModel):
    """Domain event bus settings."""

    local_transport_type: str = "memory"
    cross_domain_transport_type: str = "celery"
    name: str = "FastBrace"
    enable_event_store: bool = False
    local_event_bus_concurrency: int = Field(default=0, ge=0)
    cross_domain_event_bus_concurrency: int = Field(default=0, ge=0)


# ============================================================
# SMS Configuration
# ============================================================


class SMS(RootModel[dict[int | str, Any]]):
    """SMS provider settings supporting custom keys."""

    def __getitem__(self, key: Any) -> Any:
        if key in self.root:
            return self.root[key]
        return self.root.get(str(key))

    @property
    def access_key_id(self) -> Any:
        return self.root.get("access_key_id")

    @property
    def secret_access_key(self) -> Any:
        return self.root.get("secret_access_key")


class SMSCode(BaseModel):
    """SMS template code settings."""

    default: str = ""
    verification: str = ""
    notification: str = ""
    reminder: str = ""


class SMSErrCodes(RootModel[dict[str, str]]):
    """SMS error code mapping."""

    pass


# ============================================================
# Application Configuration
# ============================================================


class APISettings(BaseModel):
    """API response protocol and localization settings."""

    http_status_mode: Literal["envelope_200", "semantic_http"] = "envelope_200"
    default_locale: Literal["zh-CN", "en-US"] = "zh-CN"


class AppSettings(BaseSettings):
    """Main application settings loaded from YAML files and environment variables."""

    login_url: str

    service_name: str

    service_version: str

    db: Database

    api_log: LogSettings

    event_log: LogSettings

    cron_log: LogSettings

    exclude_path: list[str]

    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    api: APISettings = Field(default_factory=APISettings)

    object_storage: ObjectStorage

    redis_db: RedisDB

    jwt: JWTSettings

    rsa: RSASettings

    email: EmailSettings

    env: str = os.getenv("ENV", "dev")

    event_bus: EventBusSettings

    celery: CeleryConfig

    sms: SMS
    sms_code: SMSCode
    sms_err_codes: SMSErrCodes

    model_config = SettingsConfigDict(
        yaml_file=Path(__file__).parents[1]
        / "config"
        / "settings.{}.yaml".format(os.getenv("ENV", "dev")),
        yaml_file_encoding="utf-8",
        env_nested_delimiter="__",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Customize settings source precedence: env vars > optional settings.local.yaml > settings.{env}.yaml."""
        config_dir = Path(__file__).parents[1] / "config"
        local_yaml = config_dir / "settings.local.yaml"
        sources: list[PydanticBaseSettingsSource] = [env_settings]
        if local_yaml.is_file():
            sources.append(
                YamlConfigSettingsSource(
                    settings_cls,
                    yaml_file=local_yaml,
                    yaml_file_encoding="utf-8",
                )
            )
        sources.append(YamlConfigSettingsSource(settings_cls))
        return tuple(sources)

    @model_validator(mode="after")
    def validate_celery_config(self):
        """Interpolate Redis credentials into Celery broker and backend URLs."""
        self.celery.broker_url = self.celery.broker_url.format(
            redis_password=self.redis_db.password,
            redis_host=self.redis_db.host,
            redis_port=self.redis_db.port,
        )
        self.celery.result_backend = self.celery.result_backend.format(
            redis_password=self.redis_db.password,
            redis_host=self.redis_db.host,
            redis_port=self.redis_db.port,
        )
        return self


app_settings = AppSettings()
