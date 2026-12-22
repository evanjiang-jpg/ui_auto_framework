# -*- coding: utf-8 -*-
"""
API 契约测试示例

演示：
  1. --api-schema 开启 Schema 校验
  2. 使用 jsonschema 做严格契约校验（类型、必填、枚举）
  3. 响应结构漂移第一时间发现
"""
import allure
import pytest

from api.api_client import api_client
from api.schema_validator import validate_with_jsonschema


LOGIN_RESPONSE_SCHEMA = {
    "type": "object",
    "required": ["code", "message", "data"],
    "properties": {
        "code": {"type": "number", "enum": [0]},
        "message": {"type": "string"},
        "data": {
            "type": "object",
            "required": ["token", "expire_at"],
            "properties": {
                "token": {"type": "string", "minLength": 1},
                "expire_at": {"type": "number"},
            },
        },
    },
}


@pytest.mark.api_contract
@allure.epic("API 自动化测试框架")
@allure.feature("契约测试")
class TestApiContract:

    @pytest.mark.p0
    @allure.title("登录接口响应结构契约校验")
    def test_login_contract(self):
        resp = api_client.post("/api/login", json={
            "username": "13800138000",
            "password": "test123",
        })
        assert resp.status_code == 200
        body = resp.json()

        error = validate_with_jsonschema(body, LOGIN_RESPONSE_SCHEMA)
        assert error is None, f"契约校验失败：{error}"

    @pytest.mark.p1
    @allure.title("用户列表接口契约校验")
    def test_user_list_contract(self):
        resp = api_client.get("/api/user/list", params={"page": 1})
        assert resp.status_code == 200
        body = resp.json()

        error = validate_with_jsonschema(body, {
            "type": "object",
            "required": ["code", "data"],
            "properties": {
                "code": {"type": "number"},
                "data": {"type": "object"},
            },
        })
        assert error is None, f"契约校验失败：{error}"