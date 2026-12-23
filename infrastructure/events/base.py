#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : base.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

from abc import ABC, abstractmethod
from collections import defaultdict
from collections.abc import Generator
from datetime import datetime
from enum import Enum
from typing import Any

from loguru import logger
from pydantic import BaseModel, Field

from infrastructure.utils.id_generator import SnowflakeIDGenerator
from infrastructure.utils.oop_utils import (
    ABCSingletonMeta,
    ClsAttrCheckMixin,
    NeedImplemented,
)


class DomainEvent(BaseModel):
    """Base class for domain events."""

    aggregate_type: str
    event_type: str
    event_data: dict
    event_id: str = Field(default_factory=lambda: str(SnowflakeIDGenerator()()))
    aggregate_id: int | None = Field(default=None)
    occurred_at: datetime | None = Field(default_factory=datetime.now)
    version: int = 1
    # Whether this event is local-only or cross-domain:
    # - True (local): handled only within the current domain
    # - False (cross-domain): handled in both the current and other domains
    is_local: bool = True


class EventScope(Enum):
    """Event dispatch scope."""

    LOCAL = "local"
    CROSS = "cross"
    ALL = "all"


class BaseEventHandler(ABC, ClsAttrCheckMixin):
    """Base event handler using the template method pattern to enforce can_handle checks."""

    __type__: str = NeedImplemented()
    SUPPORTED_EVENT_TYPES: list[str] = NeedImplemented()

    def can_handle(self, event_type: str) -> bool:
        """Check whether this handler supports the given event type.

        :param event_type: Event type identifier.
        :return: True if the event type is supported.
        """
        return event_type in self.SUPPORTED_EVENT_TYPES

    def handle(self, event: DomainEvent) -> None:
        """Template method that verifies can_handle before delegating to _handle_event.

        :param event: Domain event instance.
        """
        if not self.can_handle(event.event_type):
            logger.debug(f"处理器 {self.__class__.__name__} 不支持事件类型: {event.event_type}")
            return

        # Delegate to subclass implementation
        self._handle_event(event)

    @abstractmethod
    def _handle_event(self, event: DomainEvent) -> None:
        """Concrete event handling logic to be implemented by subclasses.

        :param event: Domain event instance.
        """

class EventHandlerRegistry:
    """Registry for domain event handlers."""

    def __init__(self):
        self.handlers: dict[str, dict[str, BaseEventHandler]] = defaultdict(dict)

    def register_handler(
        self,
        domain: str,
        handler_type: str,
        handler: BaseEventHandler,
        is_local: bool = False,
    ) -> None:
        """Register an event handler."""
        if domain not in self.handlers:
            self.handlers[domain] = {}

        self.handlers[domain][self.gen_handler_key(handler_type, is_local)] = handler

    @staticmethod
    def gen_handler_key(handler_type: str, is_local: bool) -> str:
        """Generate a unique registry key for a handler."""
        if is_local:
            return f"{handler_type}.local"
        return f"{handler_type}.cross"

    def get_handler(self, domain: str, handler_type: str, is_local: bool) -> BaseEventHandler:
        """Retrieve a registered event handler."""
        return self.handlers[domain][self.gen_handler_key(handler_type, is_local)]

    def get_all_handlers(
        self, scope: EventScope | None = None
    ) -> Generator[BaseEventHandler, None, None]:
        """Yield all registered event handlers matching the optional scope."""
        for domain in self.handlers:
            for k, handler in self.handlers[domain].items():
                if scope and scope != EventScope.ALL and not k.endswith(f".{scope.value}"):
                    continue

                yield handler

    def has_handler(self, domain: str, handler_type: str, is_local: bool) -> bool:
        """Check whether a handler is registered for the domain and scope."""
        return self.gen_handler_key(handler_type, is_local) in self.handlers[domain]

    def statistics(self) -> dict[str, Any]:
        """Return summary statistics of registered handlers."""
        return {
            "total_domains": len(self.handlers),
            "total_events": sum(len(handlers) for handlers in self.handlers.values()),
        }


class BaseEventTask(ABC):
    """Abstract handle representing an asynchronous event dispatch task."""

    def __init__(self, event_id: str):
        self.event_id = event_id

    @abstractmethod
    def is_done(self) -> bool:
        """Return whether the event task has completed."""
    @abstractmethod
    def get_results(self) -> dict[str, Any]:
        """Return event task results keyed by handler type.

        :return: Mapping of handler type to handler result.
        """
    @abstractmethod
    def join(self, timeout: float | None = None) -> None:
        """Block until the event task completes."""

class BaseEventBus(metaclass=ABCSingletonMeta):
    """Abstract base event bus providing a unified pub/sub interface."""

    IS_LOCAL: bool = False

    def __init__(self):
        self._started = False
        self.handler_registry = EventHandlerRegistry()

    @property
    def is_started(self) -> bool:
        """Return whether the event bus is running."""
        return self._started

    def start(self, concurrency: int = 0) -> None:
        """Start the event bus."""
        if self._started:
            logger.warning("事件总线已启动")
            return

        self._started = True
        self._start_impl(concurrency)

    def stop(self) -> None:
        """Stop the event bus."""
        if not self._started:
            logger.warning("事件总线未启动")
            return

        self._started = False
        self._stop_impl()

    @abstractmethod
    def _start_impl(self, concurrency: int) -> None:
        """Transport-specific startup implementation."""
    @abstractmethod
    def _stop_impl(self) -> None:
        """Transport-specific shutdown implementation."""
    def subscribe(self, domain: str, handler: BaseEventHandler) -> None:
        """Subscribe an event handler to a domain."""
        if self.handler_registry.has_handler(domain, handler.__type__, self.IS_LOCAL):
            logger.debug(f"事件处理器 {domain}:{handler.__type__} 已注册")
            return

        self.handler_registry.register_handler(domain, handler.__type__, handler, self.IS_LOCAL)
        self._subscribe_handler_impl(domain, handler)
        logger.debug(f"事件处理器 {domain}:{handler.__type__} 注册成功")

    def get_handler(self, domain: str, handler_type: str) -> BaseEventHandler:
        """Retrieve a subscribed event handler."""
        return self.handler_registry.get_handler(domain, handler_type, self.IS_LOCAL)

    def get_all_handlers(
        self, scope: EventScope | None = None
    ) -> Generator[BaseEventHandler, None, None]:
        """Yield all subscribed event handlers."""
        return self.handler_registry.get_all_handlers(scope)

    @abstractmethod
    def publish_async(self, event: DomainEvent, scope: list[str] | None = None) -> BaseEventTask:
        """Publish an event asynchronously.

        :return: Handle to the dispatched event task.
        """
    @abstractmethod
    def publish_sync(self, event: DomainEvent, scope: list[str] | None = None) -> dict[str, Any]:
        """Publish an event synchronously and return handler results."""
    @abstractmethod
    def _subscribe_handler_impl(self, domain: str, handler: BaseEventHandler) -> None:
        """Transport-specific handler subscription hook."""
