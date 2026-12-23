#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : memory.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

import atexit
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

from loguru import logger

from infrastructure.events.base import (
    BaseEventBus,
    BaseEventHandler,
    BaseEventTask,
    DomainEvent,
)
from infrastructure.events.event_bus_service import EventBusService

DEFAULT_CONCURRENCY = 10


class MemoryEventTask(BaseEventTask):
    """In-memory event task backed by concurrent Futures."""

    def __init__(self, event_id: str, futures: dict[str, Future]):
        super().__init__(event_id)
        self._futures = futures

    def is_done(self) -> bool:
        """Return whether all futures have completed."""
        return all(future.done() for future in self._futures.values())

    def get_results(self) -> dict[str, Any]:
        """Return handler results keyed by handler type."""
        return {handler_type: future.result() for handler_type, future in self._futures.items()}

    def join(self, timeout: float | None = None) -> None:
        """Wait for all futures to complete."""
        for future in self._futures.values():
            future.result(timeout)


@EventBusService.register_bus("memory_event_bus")
class MemoryEventBus(BaseEventBus):
    """Local in-memory event bus backed by a thread pool."""

    IS_LOCAL: bool = True

    def __init__(self):
        super().__init__()
        self._executor: ThreadPoolExecutor | None = None
        # Register shutdown hook to clean up the thread pool on exit
        atexit.register(self._cleanup_executor)

    def _cleanup_executor(self):
        """Shut down the thread pool to prevent resource leaks."""
        if self._executor and not self._executor._shutdown:
            try:
                self._executor.shutdown(wait=False, cancel_futures=True)
                logger.debug("MemoryEventBus线程池已清理")
            except Exception:
                pass  # Ignore cleanup errors during interpreter shutdown

    def _start_impl(self, concurrency: int) -> None:
        """Start the event bus."""
        if self._executor is None:
            concurrency = concurrency if concurrency > 0 else DEFAULT_CONCURRENCY
            self._executor = ThreadPoolExecutor(
                max_workers=concurrency, thread_name_prefix="MemoryEventBus"
            )

    def _stop_impl(self) -> None:
        """Stop the event bus."""
        if self._executor:
            self._executor.shutdown(wait=True, cancel_futures=True)
            self._executor = None

    def _subscribe_handler_impl(self, domain: str, handler: BaseEventHandler) -> None:
        """Subscribe an event handler."""
    def publish_async(self, event: DomainEvent, scope: list[str] | None = None) -> MemoryEventTask:
        """Publish an event asynchronously."""
        if not self.is_started or self._executor is None:
            logger.error("内存事件总线未启动或执行器未初始化")
            return MemoryEventTask(event.event_id, {})

        results = {}
        for handler in self.get_all_handlers():
            if handler.can_handle(event.event_type):
                future = self._executor.submit(handler.handle, event)
                results[handler.__type__] = future

        return MemoryEventTask(event.event_id, results)

    def publish_sync(self, event: DomainEvent, scope: list[str] | None = None) -> dict[str, Any]:
        """Publish an event synchronously."""
        result = self.publish_async(event, scope)
        result.join()
        return result.get_results()
