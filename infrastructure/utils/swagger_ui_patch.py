#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : swagger_ui_patch.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

import base64
import os

from fastapi.openapi.docs import get_swagger_ui_html

current_dir = os.path.dirname(os.path.abspath(__file__))


# Encode local Swagger UI assets as base64 data URIs
def get_swagger_ui_bundle():
    # Read local swagger-ui-bundle.min.js file
    file_path = os.path.join(current_dir, "statics", "swagger-ui-bundle.min.js")
    with open(file_path, "rb") as f:
        content = f.read()
    return f"data:text/javascript;base64,{base64.b64encode(content).decode()}"


def get_swagger_ui_css():
    # Read local swagger-ui.min.css file
    file_path = os.path.join(current_dir, "statics", "swagger-ui.min.css")
    with open(file_path, "rb") as f:
        content = f.read()
    return f"data:text/css;base64,{base64.b64encode(content).decode()}"


# Monkey-patch Swagger UI asset URLs (must be applied before creating the FastAPI instance)
def swagger_monkey_patch(*args, **kwargs):
    return get_swagger_ui_html(
        *args,
        **kwargs,
        swagger_js_url=get_swagger_ui_bundle(),
        swagger_css_url=get_swagger_ui_css(),
    )
