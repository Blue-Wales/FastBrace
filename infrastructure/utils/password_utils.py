#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : password_utils.py
@Author  : Blue-Wales
@Date    : 2026-08-22
@Desc    : Password hashing and verification helpers with async thread offload
"""

import random
import string

import anyio
import bcrypt


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


async def hash_password_async(password: str) -> str:
    """Hash a plaintext password in a worker thread to avoid blocking the event loop."""
    return await anyio.to_thread.run_sync(hash_password, password)


async def verify_password_async(plain_password: str, hashed_password: str) -> bool:
    """Verify a password in a worker thread to avoid blocking the event loop."""
    return await anyio.to_thread.run_sync(verify_password, plain_password, hashed_password)


def generate_random_password() -> str:
    """Generate a random 12-character alphanumeric password."""
    return "".join(random.choices(string.ascii_letters + string.digits, k=12))
