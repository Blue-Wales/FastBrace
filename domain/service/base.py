#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : base.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Base domain service
"""

from domain.repo.interfaces.base import IBaseRepository


class BaseService:
    """Base domain service."""

    def __init__(self, repo: IBaseRepository | None = None):
        self.repo = repo
