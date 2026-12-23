#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : log.py
@Author  : Blue-Wales
@Desc    : Centralized Loguru logging manager
"""

import atexit
import contextlib
import os
import signal
import sys
import threading
import time
import weakref
from enum import Enum

from loguru import logger
from pydantic import BaseModel, Field

from infrastructure.core.settings import app_settings
from infrastructure.utils.oop_utils import SingletonMeta


class ModulesForLogger(Enum):
    """Logger module identifiers."""

    API = "api_log"
    EVENT_BUS = "event_log"
    CRON_JOB = "cron_log"


class LoggerParams(BaseModel):
    """Logger initialization parameters."""

    env: str | None = Field(title="环境类型", default=None)
    log_dir: str = Field(title="日志目录")
    log_name: str = Field(title="日志文件名")
    debug: bool = Field(title="是否开启debug日志", default=False)
    log_rotation: str = Field(title="主日志轮转大小")
    log_retention: int = Field(title="主日志保留数量")
    error_log_rotation: str = Field(title="错误日志轮转大小")
    error_log_retention: int = Field(title="错误日志保留数量")
    use_async_logging: bool = Field(title="是否使用异步日志队列", default=True)


class LoggerManager(metaclass=SingletonMeta):
    """Singleton logging manager."""

    def __init__(self) -> None:
        self.log_params: LoggerParams | None = None
        self._current_debug_enabled = False
        self._handler_ids: dict[str, int] = {}
        self._cleanup_registered = False
        self._shutdown_event = threading.Event()
        self._signal_handlers_registered = False

    @property
    def log_level(self):
        return "DEBUG" if self._current_debug_enabled else "INFO"

    def init_logger(self, log_params: LoggerParams):
        """Initialize log handlers and OS signal listeners."""
        self.log_params = log_params

        # Enable debug by default in dev, or force-enable when debug=True is passed
        self._current_debug_enabled = self.log_params.env == "dev" or self.log_params.debug

        os.makedirs(self.log_params.log_dir, exist_ok=True)

        # Remove default Loguru handler
        logger.remove()

        # Register configured log handlers
        self._add_log_handlers()

        # Register shutdown cleanup hooks
        self._register_cleanup_mechanisms()

        # Register OS signal handlers (Unix only)
        if hasattr(signal, "SIGUSR1") and not self._signal_handlers_registered:
            signal.signal(signal.SIGUSR1, self._handle_log_level_signal)
            signal.signal(signal.SIGUSR2, self._handle_log_info_signal)
            self._signal_handlers_registered = True
            logger.info(
                f"日志信号处理已注册: kill -USR1 {os.getpid()} (切换debug), "
                f"kill -USR2 {os.getpid()} (查看状态)"
            )

        logger.debug("日志管理器初始化完成")

    def _register_cleanup_mechanisms(self):
        """Register multiple cleanup hooks to ensure log resources are released properly."""
        if self._cleanup_registered:
            return

        self._cleanup_registered = True

        # 1. atexit callback for normal process exit
        atexit.register(self._cleanup_handlers)

        # 2. Signal handlers for process termination signals
        if hasattr(signal, "SIGTERM"):
            signal.signal(signal.SIGTERM, self._signal_cleanup_handler)
        if hasattr(signal, "SIGINT"):  # Ctrl+C
            signal.signal(signal.SIGINT, self._signal_cleanup_handler)

        # 3. Weakref finalizer invoked on garbage collection
        weakref.finalize(self, self._force_cleanup, self._handler_ids.copy())

    def _signal_cleanup_handler(self, signum, frame):
        """Signal handler that cleans up log resources and re-raises the signal."""
        logger.debug(f"收到终止信号 {signum}，开始清理日志资源...")
        self._cleanup_handlers()

        signal.signal(signum, signal.SIG_DFL)
        # Re-send signal so the process exits normally
        if signum == signal.SIGTERM:
            os.kill(os.getpid(), signal.SIGTERM)
        elif signum == signal.SIGINT:
            os.kill(os.getpid(), signal.SIGINT)

    @staticmethod
    def _force_cleanup(handler_ids_copy):
        """Force-cleanup callback invoked by the weakref finalizer."""
        with contextlib.suppress(BaseException):
            for handler_id in handler_ids_copy.values():
                logger.remove(handler_id)
            logger.complete()

    def _should_use_async_logging(self) -> bool:
        """Determine whether asynchronous queued logging should be enabled."""
        # Ensure log_params has been initialized
        if self.log_params is None:
            return False

        # 1. Explicit configuration
        if hasattr(self.log_params, "use_async_logging"):
            return self.log_params.use_async_logging

        # 2. Environment variable override
        env_async = os.environ.get("LOG_ASYNC", "").lower()
        if env_async in ("true", "1", "yes"):
            return True
        if env_async in ("false", "0", "no"):
            return False

        # 3. Default policy: async in production when not in debug or test mode;
        # use synchronous logging in dev/debug to avoid resource leaks
        return (
            self.log_params.env == "prod"
            and not self._current_debug_enabled
            and not os.environ.get("PYTEST_CURRENT_TEST")  # Disable async under pytest
        )

    def _cleanup_handlers(self):
        """Clean up log handlers to prevent resource leaks."""
        if self._shutdown_event.is_set():
            return  # Avoid duplicate cleanup

        self._shutdown_event.set()

        try:
            logger.debug("开始清理日志处理器...")

            # 1. Stop accepting new log records
            logger.stop()

            # 2. Wait for queued log records to finish flushing
            logger.complete()

            # 3. Remove all custom handlers
            for handler_name, handler_id in list(self._handler_ids.items()):
                try:
                    logger.remove(handler_id)
                    logger.debug(f"已移除日志处理器: {handler_name}")
                except (ValueError, KeyError):
                    pass  # Handler may have already been removed

            self._handler_ids.clear()

            # 4. Brief pause so background workers shut down cleanly
            time.sleep(0.1)

        except Exception as e:
            # Errors during exit should not block process termination
            print(f"日志清理警告: {e}", file=sys.stderr)

    def __init_check(func):
        """Ensure the logger manager is initialized before invoking the wrapped method."""
        def decorator(*args, **kwargs):
            if args[0].log_params is None:
                logger.warning("尚未初始化日志，请先调用init_logger方法")
                return None

            return func(*args, **kwargs)

        return decorator

    def _add_log_handlers(self):
        """Add configured file and console log handlers."""
        # Filter that injects a default request_id if missing
        def add_request_id(record):
            if "request_id" not in record["extra"]:
                record["extra"]["request_id"] = "system"
            return record

        # Decide whether to enable the async logging queue
        use_enqueue = self._should_use_async_logging()

        if use_enqueue:
            logger.info("使用异步日志队列模式")
        else:
            logger.info("使用同步日志模式")

        # Main log file: all levels, structured JSON output, size-based rotation.
        # serialize=True emits single-line JSON with escaped stack-trace newlines
        # for easy field-based parsing by log collectors without multiline regexes.
        main_handler_id = logger.add(
            os.path.join(self.log_params.log_dir, f"{self.log_params.log_name}.log"),
            rotation=self.log_params.log_rotation,  # Max size per file (e.g. 200 MB)
            retention=self.log_params.log_retention,  # Max number of rotated files to keep
            enqueue=use_enqueue,  # Use async queue based on env and config
            level=self.log_level,
            serialize=True,  # Structured JSON output for log aggregation
            format=(
                "{time:YYYY-MM-DD HH:mm:ss} | {level:<8} | "
                "{extra[request_id]} | {name}:{function}:{line} | {message}"
            ),
            compression="tar.gz",  # Compress rotated archives
            filter=add_request_id,
        )
        self._handler_ids["main"] = main_handler_id

        # Error log file: WARNING and above, structured JSON output, size-based rotation
        error_handler_id = logger.add(
            os.path.join(self.log_params.log_dir, f"{self.log_params.log_name}_error.log"),
            rotation=self.log_params.error_log_rotation,  # Smaller rotation size for error logs
            retention=self.log_params.error_log_retention,  # Max number of rotated error files
            enqueue=use_enqueue,  # Use async queue based on env and config
            level="WARNING",  # Record WARNING, ERROR, and CRITICAL only
            serialize=True,  # Structured JSON output for log aggregation
            format=(
                "{time:YYYY-MM-DD HH:mm:ss} | {level:<8} | "
                "{extra[request_id]} | {name}:{function}:{line} | {message}"
            ),
            compression="tar.gz",
            filter=add_request_id,
        )
        self._handler_ids["error"] = error_handler_id

        # Console output: always write to stderr for docker logs / log collectors
        console_handler_id = logger.add(
            sys.stderr,
            level=self.log_level,
            format=(
                "{time:YYYY-MM-DD HH:mm:ss} | {level:<8} | "
                "{extra[request_id]} | {name}:{function}:{line} | {message}"
            ),
            colorize=False,  # Disable ANSI colors to avoid escape codes in docker logs
            enqueue=False,  # Keep console output synchronous
            filter=add_request_id,
        )
        self._handler_ids["console"] = console_handler_id

    @__init_check
    def toggle_debug(self):
        """Toggle debug logging on or off."""
        # Flip debug state
        self._current_debug_enabled = not self._current_debug_enabled
        return self._refresh_log_handlers()

    @__init_check
    def turn_off_debug(self):
        """Disable debug logging."""
        self._current_debug_enabled = False
        return self._refresh_log_handlers()

    @__init_check
    def turn_on_debug(self):
        """Enable debug logging."""
        self._current_debug_enabled = True
        return self._refresh_log_handlers()

    def _refresh_log_handlers(self):
        """Recreate log handlers with the current log level."""
        # Remove existing handlers
        for handler_id in self._handler_ids.values():
            with contextlib.suppress(ValueError):
                logger.remove(handler_id)

        # Clear tracked handler IDs
        self._handler_ids.clear()

        # Re-add handlers
        self._add_log_handlers()

        status = "已开启" if self._current_debug_enabled else "已关闭"
        logger.info(f"日志debug模式{status} (PID: {os.getpid()})")

        return self._current_debug_enabled

    @__init_check
    def get_log_status(self):
        """Return current logger status metadata."""
        return {
            "debug_enabled": self._current_debug_enabled,
            "log_level": self.log_level,
            "environment": self.log_params.env,
            "log_directory": self.log_params.log_dir,
            "process_id": os.getpid(),
            "handlers_count": len(self._handler_ids),
            "async_logging": self._should_use_async_logging(),
        }

    def _handle_log_level_signal(self, signum, frame):
        """Handle SIGUSR1 to toggle debug logging."""
        if signum == signal.SIGUSR1:
            logger.info("收到信号 SIGUSR1，正在切换日志debug模式...")
            new_status = self.toggle_debug()
            # Note: do not propagate signals to child processes to avoid multiprocess issues
            logger.info(f"日志debug模式已{'开启' if new_status else '关闭'}")
        else:
            logger.info(f"收到未知信号: {signum}")

    def _handle_log_info_signal(self, signum, frame):
        """Handle SIGUSR2 to log current logger status."""
        if signum == signal.SIGUSR2:
            status = self.get_log_status()
            logger.info(f"当前日志状态: {status}")
        else:
            logger.info(f"收到未知信号: {signum}")

    def force_cleanup(self):
        """Manually trigger handler cleanup (for tests or special cases)."""
        logger.info("手动触发日志清理...")
        self._cleanup_handlers()


logger_manager = LoggerManager()


def init_logger(module_name: ModulesForLogger) -> LoggerManager:
    """Initialize the logger manager for the given module."""
    log_settings = getattr(app_settings, module_name.value)
    logger_manager.init_logger(
        LoggerParams(
            env=app_settings.env,
            log_dir=log_settings.log_dir,
            log_name=log_settings.log_name,
            debug=log_settings.debug,
            log_rotation=log_settings.log_rotation,
            log_retention=log_settings.log_retention,
            error_log_rotation=log_settings.error_log_rotation,
            error_log_retention=log_settings.error_log_retention,
            use_async_logging=log_settings.use_async_logging,
        )
    )

    if os.environ.get("LOG_DEBUG", "").lower() in ("true", "1", "yes"):
        logger_manager.turn_on_debug()
        logger.debug("通过环境变量LOG_DEBUG强制开启debug日志")

    return logger_manager
