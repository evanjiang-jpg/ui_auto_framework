# -*- coding: utf-8 -*-
"""
API 用户模块测试用例

演示：
  1. 接口前置造数 + 后置清理（api_api_setup fixture）
  2. 数据库断言（api_db_assert fixture）
  3. 列表查询断言
  4. Schema 校验
"""
import allure
import pytest

from api.api_client import api_client
from api.assertion import (
    assert_common_success, assert_response_schema,
    assert_list_non_empty, assert_field_in_list,
)


USER_LIST_SCHEMA = {
    "type": "object",
    "required": ["code", "data"],
    "properties": {
        "code": {"type": "number"},
        "message": {"type": "string"},
        "data": {
            "type": "object",
            "properties": {
                "list": {"type": "array"},
                "total": {"type": "number"},
            },
        },
    },
}


@allure.epic("API 自动化测试框架")
@allure.feature("用户模块")
class TestApiUser:

    @pytest.mark.p0
    @pytest.mark.api_user
    @allure.title("创建用户成功")
    def test_create_user(self, api_api_setup):
        user = api_api_setup.create_user(username="test_create_user")
        assert user.get("id"), "应返回用户 ID"

    @pytest.mark.p1
    @pytest.mark.api_user
    @allure.title("查询用户列表")
    def test_list_users(self):
        resp = api_client.get("/api/user/list", params={"page": 1, "size": 10})
        assert_common_success(resp)
        assert_response_schema(resp, USER_LIST_SCHEMA)
        lst = assert_list_non_empty(resp, "data.list")
        assert "id" in lst[0]

    @pytest.mark.p1
    @pytest.mark.api_user
    @allure.title("数据库断言：创建用户后查库验证")
    def test_create_user_db_assert(self, api_api_setup, api_db_assert):
        user = api_api_setup.create_user(username="test_db_user")
        api_db_assert.table_should_exist("users")
        api_db_assert.row_should_exist("users", {"username": "test_db_user"})

    @pytest.mark.p2
    @pytest.mark.api_user
    @allure.title("重复用户名创建应失败")
    def test_create_user_duplicate(self, api_api_setup):
        api_api_setup.create_user(username="test_dup_user")
        resp = api_client.post("/api/user/create", json={
            "username": "test_dup_user",
            "password": "Test@123",
        })
        assert resp.status_code != 200, "重复用户名应创建失败"