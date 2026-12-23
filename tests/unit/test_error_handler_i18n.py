#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : test_error_handler_i18n.py
@Author  : Blue-Wales
@Date    : 2026-12-23
@Desc    : Unit tests for bilingual error catalog and configurable HTTP status mode
"""

import json

from starlette.requests import Request

from infrastructure.core.enum_var import ErrorCode
from infrastructure.core.error_handler import build_error_response, resolve_locale
from infrastructure.core.settings import app_settings


def _make_request(accept_language: str | None = None) -> Request:
    """Create a minimal Starlette Request with an optional Accept-Language header."""
    headers = []
    if accept_language is not None:
        headers.append((b"accept-language", accept_language.encode("utf-8")))
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/test",
        "headers": headers,
    }
    return Request(scope)


def test_resolve_locale_from_accept_language():
    """Verify Accept-Language negotiation between zh-CN and en-US."""
    assert resolve_locale(_make_request("en-US,en;q=0.9")) == "en-US"
    assert resolve_locale(_make_request("zh-CN,zh;q=0.9,en;q=0.8")) == "zh-CN"
    assert resolve_locale(_make_request("fr-FR")) == app_settings.api.default_locale
    assert resolve_locale(_make_request(None)) == app_settings.api.default_locale


def test_error_response_envelope_200_and_bilingual_messages(monkeypatch):
    """Verify envelope_200 mode returns HTTP 200 with localized error titles."""
    monkeypatch.setattr(app_settings.api, "http_status_mode", "envelope_200")

    en_resp = build_error_response(
        _make_request("en-US"), ErrorCode.not_found_error, "User does not exist"
    )
    assert en_resp.status_code == 200
    en_body = json.loads(en_resp.body)
    assert en_body["code"] == ErrorCode.not_found_error.value
    assert en_body["error"] == "Resource not found"
    assert en_body["error_message"] == "User does not exist"

    zh_resp = build_error_response(
        _make_request("zh-CN"), ErrorCode.authorization_error, "Token已过期"
    )
    assert zh_resp.status_code == 200
    zh_body = json.loads(zh_resp.body)
    assert zh_body["code"] == ErrorCode.authorization_error.value
    assert zh_body["error"] == "身份认证失败，请重新登录"


def test_error_response_semantic_http_mode(monkeypatch):
    """Verify semantic_http mode returns standard HTTP error status codes."""
    monkeypatch.setattr(app_settings.api, "http_status_mode", "semantic_http")

    resp_404 = build_error_response(
        _make_request("en-US"), ErrorCode.not_found_error, "Missing user"
    )
    assert resp_404.status_code == 404

    resp_401 = build_error_response(
        _make_request("en-US"), ErrorCode.authorization_error, "Expired token"
    )
    assert resp_401.status_code == 401

    resp_403 = build_error_response(
        _make_request("en-US"), ErrorCode.permission_denied_error, "Forbidden"
    )
    assert resp_403.status_code == 403
