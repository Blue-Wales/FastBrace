#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : page_request.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Common pagination request body model
"""

from pydantic import BaseModel, Field


class PageRequest(BaseModel):
    """Common pagination request parameters."""

    page: int | None = Field(default=None, description="当前页码", gt=0)
    page_size: int | None = Field(default=None, description="每页记录数", gt=0)
