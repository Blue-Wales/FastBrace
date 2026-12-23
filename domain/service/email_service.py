#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : email_service.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Email domain service backed by third-party SMTP
"""

from domain.repo.interfaces.base import IBaseRepository
from domain.service.base import BaseService
from domain.value_object.email_message import EmailMessage
from infrastructure.core.container import domain_service_factory
from infrastructure.core.enum_var import BeanScope
from infrastructure.utils.email_utils import EmailSender


@domain_service_factory.autowire("email_domain_service", scope=BeanScope.PROTOTYPE.value)
class SMTPEmailService(BaseService):
    """SMTP-based email domain service implementation."""

    def __init__(self, repo: IBaseRepository | None = None):
        super().__init__(repo)
        self.email_sender = EmailSender()

    def send_email(self, email: EmailMessage) -> bool:
        """Send an email message."""
        return self.email_sender.send_email(
            to=[str(addr) for addr in email.to],
            subject=email.subject,
            body=email.body,
            is_html=email.is_html,
            cc=[str(addr) for addr in email.cc],
            bcc=[str(addr) for addr in email.bcc],
        )
