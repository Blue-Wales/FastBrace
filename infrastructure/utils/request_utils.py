#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : request_utils.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

from fastapi import Request


def get_client_ip(request: Request) -> str:
    """Extract the real client IP address from the request.

    Priority order:
    1. X-Forwarded-For (load balancer / proxy)
    2. X-Real-IP (Nginx proxy)
    3. X-Original-Forwarded-For (certain CDNs)
    4. request.client.host (direct connection)

    :param request: FastAPI Request object
    :return: Client IP address
    """
    # 1. Check X-Forwarded-For header (most common)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # X-Forwarded-For may contain multiple IPs: "client, proxy1, proxy2"
        # Take the first IP as the original client IP
        return forwarded_for.split(",")[0].strip()

    # 2. Check X-Real-IP header (commonly set by Nginx)
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()

    # 3. Check other possible proxy headers
    original_forwarded = request.headers.get("X-Original-Forwarded-For")
    if original_forwarded:
        return original_forwarded.split(",")[0].strip()

    # 4. Direct connection fallback from request.client
    if request.client:
        return request.client.host

    # 5. Default fallback when IP cannot be determined
    return "unknown"


def get_client_info(request: Request) -> dict:
    """Collect full client information from the request.

    :param request: FastAPI Request object
    :return: Dictionary containing IP, User-Agent, port, and request metadata
    """
    return {
        "ip": get_client_ip(request),
        "port": request.client.port if request.client else None,
        "user_agent": request.headers.get("User-Agent", ""),
        "host": request.headers.get("Host", ""),
        "method": request.method,
        "url": str(request.url),
        "path": request.url.path,
        "query_params": dict(request.query_params),
        "headers": {
            "x-forwarded-for": request.headers.get("X-Forwarded-For"),
            "x-real-ip": request.headers.get("X-Real-IP"),
            "x-forwarded-proto": request.headers.get("X-Forwarded-Proto"),
            "referer": request.headers.get("Referer"),
        },
    }


def is_internal_ip(ip: str) -> bool:
    """Check whether an IP address belongs to an internal/private range.

    :param ip: IP address string
    :return: True if the IP is internal, False otherwise
    """
    if ip == "unknown":
        return False

    # Internal/private IP prefixes
    internal_ranges = [
        "127.",  # 127.0.0.0/8 - loopback
        "10.",  # 10.0.0.0/8 - Class A private range
        "192.168.",  # 192.168.0.0/16 - Class C private range
        "172.16.",  # 172.16.0.0/12 - Class B private range start
        "172.17.",
        "172.18.",
        "172.19.",
        "172.20.",
        "172.21.",
        "172.22.",
        "172.23.",
        "172.24.",
        "172.25.",
        "172.26.",
        "172.27.",
        "172.28.",
        "172.29.",
        "172.30.",
        "172.31.",  # Class B private range end
        "169.254.",  # 169.254.0.0/16 - link-local
        "::1",  # IPv6 loopback
        "fc00:",  # IPv6 unique local address
        "fe80:",  # IPv6 link-local address
    ]

    return any(ip.startswith(prefix) for prefix in internal_ranges)


def get_real_client_ip(request: Request, trusted_proxies: list | None = None) -> str:
    """Get the real client IP while honoring only trusted proxies.

    :param request: FastAPI Request object
    :param trusted_proxies: List of trusted proxy IP addresses
    :return: Real client IP address
    """
    if trusted_proxies is None:
        trusted_proxies = ["127.0.0.1", "localhost", "::1"]

    # Get direct peer IP
    direct_ip = request.client.host if request.client else "unknown"

    # Return direct IP if peer is not a trusted proxy
    if direct_ip not in trusted_proxies:
        return direct_ip

    # Trust forwarding headers when behind a trusted proxy
    return get_client_ip(request)
