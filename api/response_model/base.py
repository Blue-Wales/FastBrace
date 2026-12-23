#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : base.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Base response model
"""

from typing import Any

from pydantic import BaseModel, Field


class BaseResModel(BaseModel):
    """Base response info model."""

    result: Any = Field(title="结果")
