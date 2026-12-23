#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : user_events.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : User domain events
"""

from enum import Enum

from infrastructure.events.base import DomainEvent


class UserEventType(Enum):
    """User event types."""

    CREATED = "user.created"
    PASSWORD_CHANGED = "user.password_changed"
    STATUS_CHANGED = "user.status_changed"
    DELETED = "user.deleted"


class _BaseUserEvent(DomainEvent):
    """Base class for user domain events."""

    aggregate_type: str = "User"
    is_local: bool = False


class UserCreatedEvent(_BaseUserEvent):
    """Event emitted when a user is created."""

    event_type: str = UserEventType.CREATED.value


class UserPasswordChangedEvent(_BaseUserEvent):
    """Event emitted when a user's password is changed."""

    event_type: str = UserEventType.PASSWORD_CHANGED.value


class UserStatusChangedEvent(_BaseUserEvent):
    """Event emitted when a user's status changes."""

    event_type: str = UserEventType.STATUS_CHANGED.value


class UserDeletedEvent(_BaseUserEvent):
    """Event emitted when a user is deleted."""

    event_type: str = UserEventType.DELETED.value
