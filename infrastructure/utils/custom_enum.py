#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : custom_enum.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

from enum import Enum


class BaseCodeLabelEnum(Enum):
    """Base enum class supporting a code-label structure.

    Features:
    1. Uses the first tuple element as value (code).
    2. Attaches a label attribute to each member.
    3. Provides a classmethod to look up the label by code.
    """

    def __new__(cls, code: int, label: str):
        # Handle (code, label) tuple arguments when creating enum members
        obj = object.__new__(cls)
        obj._value_ = code
        obj.label = label
        return obj

    @classmethod
    def get_name(cls, code: int) -> str:
        """Return the display label for the given code, or a default fallback if not found."""
        member = cls._value2member_map_.get(code)
        return member.label if member else "未知类型"
