#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : email.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Email domain service protocol interface
"""

from typing import Protocol, runtime_checkable

from domain.value_object.email_message import EmailMessage


@runtime_checkable
class IEmailService(Protocol):
    """Domain contract for sending validated email messages.

    Event handlers and application services depend only on this contract, without
    coupling to SMTP, retry, or connection configuration details. Marked
    `runtime_checkable` so event handlers can validate container-provided
    implementations at runtime.
    """

    def send_email(self, email: EmailMessage) -> bool:
        """Send a validated email message.

        Args:
            email: Email value object containing recipients, subject, body, CC/BCC, and format.

        Returns:
            `True` if the mail provider accepted the message, otherwise `False`.

        Raises:
            Exception: Unhandled configuration, connection, or formatting errors from the provider.
        """
        ...
