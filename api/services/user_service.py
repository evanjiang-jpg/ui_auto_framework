# -*- coding: utf-8 -*-
"""
用户接口 Service

封装用户 CRUD + 列表查询的业务语义。
响应里的 data 字段自动拆包，用例层拿到的是 dict/list，不用关心 code/message 外壳。
"""
from typing import Any, Dict, List, Optional

from api.services.base_service import BaseService


class UserService(BaseService):
    PATH_PREFIX = "/api/user"

    def create(self, username: str, password: str, **overrides) -> Dict[str, Any]:
        """创建用户，返回用户对象（含 id）"""
        body = {"username": username, "password": password}
        body.update(overrides)
        resp = self.post("", json=body)
        resp.assert_status(200)
        data = self.data(resp)
        if not data:
            raise RuntimeError(f"创建用户失败: {resp.text[:300]}")
        return data

    def get(self, user_id: Any) -> Dict[str, Any]:
        """查询单个用户"""
        resp = super().get(f"/{user_id}")
        resp.assert_status(200)
        return self.data(resp)

    def list(self, page: int = 1, size: int = 10, **filters) -> List[Dict[str, Any]]:
        """查询用户列表"""
        params = {"page": page, "size": size}
        params.update(filters)
        resp = super().get("", params=params)
        resp.assert_status(200)
        data = self.data(resp) or {}
        return data.get("list", []) if isinstance(data, dict) else []

    def list_with_meta(self, page: int = 1, size: int = 10, **filters) -> Dict[str, Any]:
        """查询用户列表（含分页元信息）"""
        params = {"page": page, "size": size}
        params.update(filters)
        resp = super().get("", params=params)
        resp.assert_status(200)
        return self.data(resp) or {}

    def update(self, user_id: Any, **fields) -> Dict[str, Any]:
        """更新用户信息"""
        resp = self.put(f"/{user_id}", json=fields)
        resp.assert_status(200)
        return self.data(resp) or {}

    def delete(self, user_id: Any) -> bool:
        """删除用户，返回 True/False"""
        resp = super().delete(f"/{user_id}")
        return resp.status_code == 200

    def exists(self, username: str) -> bool:
        """判断用户名是否存在"""
        users = self.list(username=username)
        return any(u.get("username") == username for u in users)