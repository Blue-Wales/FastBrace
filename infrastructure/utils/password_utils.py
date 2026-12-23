#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : password_utils.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

import random
import string

import bcrypt


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt.

    :param password: Plaintext password
    :return: Bcrypt-hashed password string
    """
    # Generate salt and hash password
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash.

    :param plain_password: Plaintext password
    :param hashed_password: Stored password hash
    :return: True if the password matches, False otherwise
    """
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def generate_random_password() -> str:
    """Generate a random 12-character alphanumeric password.

    :return: Random password string
    """
    return "".join(random.choices(string.ascii_letters + string.digits, k=12))
