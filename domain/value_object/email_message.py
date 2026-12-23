#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : email_message.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Email message value objects
"""

from itertools import chain

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class EmailAttachment(BaseModel):
    """Immutable email attachment value object."""

    model_config = ConfigDict(frozen=True)

    filename: str = Field(..., description="文件名")
    content: bytes = Field(..., description="文件内容")
    content_type: str = Field(default="application/octet-stream", description="MIME类型")

    def __hash__(self):
        """Support hashing so attachments can be deduplicated in a set."""
        return hash((self.filename, self.content, self.content_type))


class EmailMessage(BaseModel):
    """Immutable email message value object."""

    model_config = ConfigDict(frozen=True)

    to: list[EmailStr] = Field(..., description="收件人邮箱列表")
    subject: str = Field(..., description="邮件主题")
    body: str = Field(..., description="邮件正文")
    is_html: bool = Field(default=False, description="是否为HTML格式")
    cc: list[EmailStr] = Field(default_factory=list, description="抄送邮箱列表")
    bcc: list[EmailStr] = Field(default_factory=list, description="密送邮箱列表")
    attachments: list[EmailAttachment] = Field(default_factory=list, description="附件列表")

    @field_validator("to")
    @classmethod
    def validate_to_not_empty(cls, v):
        """Ensure the recipient list is not empty."""
        if not v or len(v) == 0:
            raise ValueError("收件人列表不能为空")
        return v

    @field_validator("subject")
    @classmethod
    def validate_subject_not_empty(cls, v):
        """Ensure the email subject is not empty."""
        if not v or len(v.strip()) == 0:
            raise ValueError("邮件主题不能为空")
        return v.strip()

    @property
    def all_recipients(self) -> list[str]:
        """Return all unique recipients across to, cc, and bcc."""
        return list(set(chain(self.to, self.cc, self.bcc)))

    @property
    def has_attachments(self) -> bool:
        """Check whether the message includes attachments."""
        return len(self.attachments) > 0

    def with_attachment(self, attachment: EmailAttachment) -> "EmailMessage":
        """Return a new EmailMessage with the given attachment added."""
        return EmailMessage(
            to=self.to,
            subject=self.subject,
            body=self.body,
            is_html=self.is_html,
            cc=self.cc,
            bcc=self.bcc,
            attachments=list(set(chain(self.attachments, [attachment]))),
        )

    def with_cc(self, cc_emails: list[EmailStr]) -> "EmailMessage":
        """Return a new EmailMessage with the given CC recipients added."""
        return EmailMessage(
            to=self.to,
            subject=self.subject,
            body=self.body,
            is_html=self.is_html,
            cc=list(set(chain(self.cc, cc_emails))),
            bcc=self.bcc,
            attachments=self.attachments,
        )

    def with_bcc(self, bcc_emails: list[EmailStr]) -> "EmailMessage":
        """Return a new EmailMessage with the given BCC recipients added."""
        return EmailMessage(
            to=self.to,
            subject=self.subject,
            body=self.body,
            is_html=self.is_html,
            cc=self.cc,
            bcc=list(set(chain(self.bcc, bcc_emails))),
            attachments=self.attachments,
        )
