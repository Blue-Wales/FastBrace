#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : permission_constants.py
@Author  : Blue-Wales
@Date    : 2026-08-25
@Desc    : Permission resource initialization constants
"""

from typing import Any

# Starting IDs for permission resources: offset from legacy records; entity IDs use a separate high range
PERMISSION_START_ID = 104
PERMISSION_START_ENTITY_ID = 1000000

# Permission action code -> display name mapping used when composing resource names
PERMISSION_ACTION_NAMES: dict[str, str] = {
    "View": "查看",
    "Add": "新增",
    "Edit": "编辑",
    "Delete": "删除",
    "Export": "导出",
    "Import": "导入",
    "ChangeStatus": "修改状态",
    "ChangePassword": "修改密码",
    "AddTags": "批量添加标签到",
    "Sync": "同步",
    "Bind": "绑定",
    "Update": "更新",
    "AddUsers": "批量添加用户到",
}

# Permission resource tree configuration.
# Keys in permission_map correspond to PermissionLevel codes (1: View / 2: Operate / 3: Export),
# and values are the action codes generated under that level.
# Route and menu metadata (route_path/route_name/component/redirect/icon/sort_order/is_hidden/keep_alive/meta)
# follows a framework-agnostic convention that frontends can map to Vben / Pure / Arco / shadcn-admin, etc.
PERMISSION_MAPPING: list[dict[str, Any]] = [
    {
        "code": "Dashboard",
        "name": "仪表盘",
        "description": "仪表盘模块",
        "route_path": "/dashboard",
        "route_name": "Dashboard",
        "component": "/dashboard/index",
        "redirect": None,
        "icon": "lucide:layout-dashboard",
        "sort_order": 1,
        "is_hidden": False,
        "keep_alive": True,
        "meta": {"locale": "menu.dashboard", "requiresAuth": True, "group": "概览"},
        "permission_map": {1: ["View"], 2: [], 3: []},
        "children": [],
    },
    {
        "code": "UserManage",
        "name": "用户管理",
        "description": "用户管理模块",
        "route_path": "/system",
        "route_name": "UserManage",
        "component": "LAYOUT",
        "redirect": "/system/account",
        "icon": "lucide:users",
        "sort_order": 10,
        "is_hidden": False,
        "keep_alive": True,
        "meta": {"locale": "menu.system", "requiresAuth": True, "group": "系统管理"},
        "permission_map": {1: ["View"], 2: [], 3: []},
        "children": [
            {
                "code": "UserManage.Account",
                "name": "账户",
                "description": "账户模块",
                "route_path": "/system/account",
                "route_name": "UserManageAccount",
                "component": "/system/account/index",
                "redirect": None,
                "icon": "lucide:user-cog",
                "sort_order": 11,
                "is_hidden": False,
                "keep_alive": True,
                "meta": {"locale": "menu.system.account", "requiresAuth": True},
                "permission_map": {
                    1: ["View"],
                    2: ["Add", "Edit", "Delete", "ChangeStatus", "ChangePassword"],
                    3: [],
                },
            },
            {
                "code": "UserManage.Role",
                "name": "角色",
                "description": "角色模块",
                "route_path": "/system/role",
                "route_name": "UserManageRole",
                "component": "/system/role/index",
                "redirect": None,
                "icon": "lucide:shield-check",
                "sort_order": 12,
                "is_hidden": False,
                "keep_alive": True,
                "meta": {"locale": "menu.system.role", "requiresAuth": True},
                "permission_map": {
                    1: ["View"],
                    2: ["Add", "Edit", "Delete", "AddUsers"],
                    3: [],
                },
            },
            {
                "code": "UserManage.Department",
                "name": "部门",
                "description": "部门模块",
                "route_path": "/system/department",
                "route_name": "UserManageDepartment",
                "component": "/system/department/index",
                "redirect": None,
                "icon": "lucide:building-2",
                "sort_order": 13,
                "is_hidden": False,
                "keep_alive": True,
                "meta": {"locale": "menu.system.department", "requiresAuth": True},
                "permission_map": {
                    1: ["View"],
                    2: ["Add", "Edit", "Delete", "AddUsers"],
                    3: [],
                },
            },
        ],
    },
]
