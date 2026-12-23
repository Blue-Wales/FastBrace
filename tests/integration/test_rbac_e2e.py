#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : test_rbac_e2e.py
@Author  : Blue-Wales
@Date    : 2026-12-23
@Desc    : End-to-end async integration tests for auth, RBAC, role switching, user CRUD, and local storage
"""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from infrastructure.core.app import create_app
from infrastructure.core.enum_var import ErrorCode, FileType, PermissionLevel, Permissions
from infrastructure.core.settings import app_settings
from infrastructure.utils import database
from infrastructure.utils.admin_constants import ADMIN_PASSWORD, ADMIN_USERNAME
from scripts.init_database import create_model_tables, init_admin_user, load_all_models
from scripts.permission_init import PermissionResourceInitializer


@pytest.fixture
async def async_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Build an isolated FastAPI app backed by SQLite, in-memory cache, and local file storage."""
    db_file = tmp_path / "test_fastbrace.db"
    upload_dir = tmp_path / "uploads"

    monkeypatch.setattr(app_settings.db, "drivername", "sqlite+aiosqlite")
    monkeypatch.setattr(app_settings.db, "database", str(db_file))
    monkeypatch.setattr(app_settings.redis_db, "backend", "memory")
    monkeypatch.setattr(
        app_settings.jwt, "secret_key", "fastbrace-test-jwt-secret-key-at-least-32-bytes"
    )
    monkeypatch.setattr(app_settings.rsa, "enabled", False)
    monkeypatch.setattr(app_settings.object_storage, "provider", "local")
    monkeypatch.setattr(app_settings.object_storage, "local_dir", str(upload_dir))
    monkeypatch.setattr(app_settings.object_storage, "object_domain", "http://test/uploads/")
    monkeypatch.setattr(app_settings.object_storage, "upload_path", "")
    monkeypatch.setattr(app_settings.api, "http_status_mode", "envelope_200")
    monkeypatch.setattr(app_settings.event_bus, "local_transport_type", "memory")
    monkeypatch.setattr(app_settings.event_bus, "cross_domain_transport_type", "memory")

    app = create_app(app_settings)

    load_all_models()
    sync_engine = database.init_sync_database(app_settings.db)
    create_model_tables(sync_engine)
    assert init_admin_user()
    initializer = PermissionResourceInitializer()
    assert initializer.initialize_permissions(force_recreate=True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client, upload_dir

    await app.state.engine.dispose()
    await app.state.redis_db.disconnect()


async def _login_admin(client: AsyncClient) -> tuple[str, str]:
    """Authenticate as default super-admin and return (access_token, refresh_token)."""
    resp = await client.post(
        "/login",
        json={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 200
    assert body["access_token"]
    assert body["refresh_token"]
    return body["access_token"], body["refresh_token"]


async def test_health_auth_refresh_logout_and_bilingual_errors(async_client):
    """Verify health probe, login, refresh, logout revocation, and bilingual error localization."""
    client, _ = async_client

    health_resp = await client.get("/health")
    assert health_resp.status_code == 200
    health_data = health_resp.json()
    assert health_data["status"] == "healthy"
    assert health_data["components"]["database"]["status"] == "healthy"
    assert health_data["components"]["redis"]["status"] == "healthy"

    # Unauthenticated request returns localized English error when Accept-Language is en-US
    unauth_en = await client.get("/users/me", headers={"Accept-Language": "en-US"})
    assert unauth_en.status_code == 200
    assert unauth_en.json()["code"] == ErrorCode.authorization_error.value
    assert "Authentication failed" in unauth_en.json()["error"]

    # Login and verify profile and role endpoints
    access_token, refresh_token = await _login_admin(client)
    auth_headers = {"Authorization": f"Bearer {access_token}"}

    me_resp = await client.get("/users/me", headers=auth_headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["code"] == 200
    assert me_resp.json()["data"]["user_id"] == "1"

    role_resp = await client.get("/current-role", headers=auth_headers)
    assert role_resp.status_code == 200
    assert role_resp.json()["role_id"] == "1"

    # Refresh token issues a valid new access token
    refresh_resp = await client.post("/refresh-token", json={"refresh_token": refresh_token})
    assert refresh_resp.status_code == 200
    assert refresh_resp.json()["code"] == 200
    assert refresh_resp.json()["access_token"]

    # Logout revokes the access token immediately in the in-memory Redis store
    logout_resp = await client.post(
        "/logout",
        json={"refresh_token": refresh_token},
        headers=auth_headers,
    )
    assert logout_resp.status_code == 200
    assert logout_resp.json()["code"] == 200

    revoked_resp = await client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {access_token}", "Accept-Language": "en-US"},
    )
    assert revoked_resp.status_code == 200
    assert revoked_resp.json()["code"] == ErrorCode.authorization_error.value


async def test_role_closure_tree_permissions_and_role_hot_switch(async_client):
    """Verify closure-table role creation, permission saving, dynamic menus, and role hot switching."""
    client, _ = async_client
    access_token, _ = await _login_admin(client)
    headers = {"Authorization": f"Bearer {access_token}"}

    # 1. Create a child role under super-admin (role_id=1)
    add_role_resp = await client.post(
        "/role/add",
        json={
            "parent_root_id": 1,
            "name": "Auditor",
            "code": "auditor",
            "permissions": {Permissions.ACCOUNT.value: [PermissionLevel.VIEW.value]},
        },
        headers=headers,
    )
    assert add_role_resp.status_code == 200
    assert add_role_resp.json()["code"] == 200
    child_role_id = int(add_role_resp.json()["data"]["result"])

    # 2. Verify closure-table hierarchy tree contains the new child role
    tree_resp = await client.get("/role/tree", params={"role_id": 1}, headers=headers)
    assert tree_resp.status_code == 200
    tree_data = tree_resp.json()["data"]
    assert str(tree_data["role_id"]) == "1"
    assert any(child["code"] == "auditor" for child in tree_data["child_role"])

    # 3. Save updated permissions for the child role and inspect detailed menu tree
    save_perm_resp = await client.post(
        "/permissions/role/save",
        json={
            "role_id": child_role_id,
            "permissions": {
                Permissions.ACCOUNT.value: [PermissionLevel.VIEW.value],
                Permissions.ROLE.value: [PermissionLevel.VIEW.value],
            },
        },
        headers=headers,
    )
    assert save_perm_resp.status_code == 200
    assert save_perm_resp.json()["code"] == 200
    assert save_perm_resp.json()["data"]["success"] is True

    detailed_resp = await client.get("/permissions/user/detailed", headers=headers)
    assert detailed_resp.status_code == 200
    assert detailed_resp.json()["code"] == 200
    assert len(detailed_resp.json()["data"]) > 0

    # 4. Assign child role to admin user (entity_id=1) and hot-switch active role
    assign_resp = await client.post(
        "/role/add_users",
        json={"role_id": child_role_id, "user_ids": [1]},
        headers=headers,
    )
    assert assign_resp.status_code == 200
    assert assign_resp.json()["code"] == 200

    switch_resp = await client.post(
        "/switch-role",
        json={"role_id": child_role_id},
        headers=headers,
    )
    assert switch_resp.status_code == 200
    assert switch_resp.json()["code"] == 200
    switched_token = switch_resp.json()["access_token"]

    switched_role_resp = await client.get(
        "/current-role",
        headers={"Authorization": f"Bearer {switched_token}"},
    )
    assert switched_role_resp.status_code == 200
    assert switched_role_resp.json()["role_id"] == str(child_role_id)
    assert switched_role_resp.json()["role_name"] == "Auditor"


async def test_user_crud_and_local_file_upload(async_client):
    """Verify full async user CRUD lifecycle and zero-config local file upload."""
    client, upload_dir = async_client
    access_token, _ = await _login_admin(client)
    headers = {"Authorization": f"Bearer {access_token}"}

    # 1. Create a user
    create_resp = await client.post(
        "/users",
        json={
            "username": "alice_e2e",
            "name": "Alice",
            "nick_name": "Alice",
            "mobile": "13900001111",
            "email": "alice@example.com",
            "password": "Password123!",
            "gender": 2,
            "roles": [1],
        },
        headers=headers,
    )
    assert create_resp.status_code == 200
    assert create_resp.json()["code"] == 200
    user_id = create_resp.json()["data"]["result"]

    # 2. Paginated list returns the newly created user
    list_resp = await client.get(
        "/users",
        params={"page": 1, "page_size": 10, "name": "Alice"},
        headers=headers,
    )
    assert list_resp.status_code == 200
    list_data = list_resp.json()["data"]
    assert list_data["total"] == 1
    assert list_data["items"][0]["user_id"] == user_id

    # 3. Detail and edit endpoints succeed
    detail_resp = await client.get(f"/users/{user_id}", headers=headers)
    assert detail_resp.status_code == 200
    assert detail_resp.json()["data"]["username"] == "alice_e2e"

    edit_resp = await client.post(
        f"/users/{user_id}",
        json={"name": "Alice Updated", "mobile": "13900002222", "roles": [1]},
        headers=headers,
    )
    assert edit_resp.status_code == 200
    assert edit_resp.json()["code"] == 200

    # 4. Upload an attachment via local storage provider and verify static serving + profile save
    upload_resp = await client.post(
        "/file/upload",
        data={"file_type": FileType.personal_avatar.name},
        files={"file": ("avatar.png", b"\x89PNG\r\n\x1a\nfake-png-bytes", "image/png")},
        headers=headers,
    )
    assert upload_resp.status_code == 200
    assert upload_resp.json()["code"] == 200
    uploaded_url = upload_resp.json()["data"]["file_path"]
    assert uploaded_url.startswith("http://test/uploads/")
    saved_files = list(upload_dir.rglob("*.png"))
    assert len(saved_files) == 1

    # Static /uploads route serves uploaded files without requiring Bearer auth
    static_path = "/uploads/" + uploaded_url.split("/uploads/", 1)[1]
    static_resp = await client.get(static_path)
    assert static_resp.status_code == 200
    assert static_resp.content == b"\x89PNG\r\n\x1a\nfake-png-bytes"

    # Self-service POST /users/me persists avatar & nickname even for admin
    profile_resp = await client.post(
        "/users/me",
        json={
            "nick_name": "Super Admin",
            "personal_avatar": [
                {"file_name": "avatar.png", "file_path": static_path}
            ],
        },
        headers=headers,
    )
    assert profile_resp.status_code == 200
    assert profile_resp.json()["code"] == 200

    me_resp = await client.get("/users/me", headers=headers)
    assert me_resp.status_code == 200
    me_data = me_resp.json()["data"]
    assert me_data["nick_name"] == "Super Admin"
    assert me_data["personal_avatar"][0]["file_path"] == static_path

    # 5. Delete the user
    delete_resp = await client.delete(f"/users/{user_id}", headers=headers)
    assert delete_resp.status_code == 200
    assert delete_resp.json()["code"] == 200
