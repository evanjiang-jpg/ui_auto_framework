# -*- coding: utf-8 -*-
"""
登录接口 Service

Service Object 模式的业务层。路径、请求结构、响应解析都封装在这里，
用例层只写 LoginService().do_login(user, pwd) 这样的业务语义调用。

Service 可以被：
  · 测试用例直接调用（api_testcases/）
  · pytest fixture 调用（api_plugin/fixtures.py 的 api_auth）
  · 其他 Service 调用（比如 OrderService 要先登录，就组合 LoginService）

典型扩展点：
  · 新增登录方式（OAuth2 / 短信验证码）：加方法 do_login_by_sms / do_login_by_oauth
  · 登录后要拿更多信息：修改 do_login 返回值
"""
from typing import Any, Dict, Optional

from api.services.base_service import BaseService
from api.api_client import api_client


class LoginService(BaseService):
    PATH_PREFIX = "/api/login"

    # ------------------------------------------------------------------
    # 主业务动作
    # ------------------------------------------------------------------
    def do_login(self, username: str, password: str, remember: bool = True) -> str:
        """账号密码登录，返回 token（登录失败抛异常）"""
        resp = self.post("", json={
            "username": username,
            "password": password,
            "remember": remember,
        })
        resp.assert_status(200)
        token = resp._dig(resp.json(), "data.token") or resp._dig(resp.json(), "token")
        if not token:
            raise RuntimeError(
                f"登录成功但未拿到 token，响应: {resp.text[:300]}"
            )
        self.client.set_bearer_token(token)
        return token

    def do_login_forbidden(self, username: str, password: str) -> None:
        """预期登录失败的场景：断言返回错误码，不抛异常"""
        resp = self.post("", json={"username": username, "password": password})
        resp.assert_status_not(200)

    def do_logout(self) -> None:
        """登出 —— 清掉本地 token"""
        self.post("/logout")
        api_client.clear_auth()

    # ------------------------------------------------------------------
    # 辅助
    # ------------------------------------------------------------------
    def verify_token(self, token: str) -> bool:
        """校验 token 是否有效"""
        resp = self.get("/verify", headers={"Authorization": f"Bearer {token}"})
        return resp.status_code == 200 and resp.json().get("code") == 0