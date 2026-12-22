# -*- coding: utf-8 -*-
"""
API 登录模块测试用例

演示：
  1. 基础登录成功/失败
  2. 数据驱动（复用 common/data_reader，共用层）
  3. ResponseWrapper 链式断言
  4. 业务码断言（api.assertion.assert_common_success）
"""
import allure
import pytest

from api.api_client import api_client
from api.assertion import assert_common_success, assert_common_failure
from common.data_reader import load_test_data


login_api_data = load_test_data("login_test_data")


@allure.epic("API 自动化测试框架")
@allure.feature("登录模块")
class TestApiLogin:

    @pytest.mark.api_smoke
    @pytest.mark.p0
    @pytest.mark.api_login
    @allure.title("正确账号密码登录成功")
    def test_login_success(self):
        resp = api_client.post("/api/login", json={
            "username": "13800138000",
            "password": "test123",
        })
        assert_common_success(resp)
        resp.assert_json_field("data.token", lambda v: v and v.startswith("token_"))

    @pytest.mark.p0
    @pytest.mark.api_login
    @pytest.mark.parametrize("case", login_api_data, ids=lambda c: c["case_name"])
    def test_login_data_driven(self, case):
        resp = api_client.post("/api/login", json={
            "username": case["username"],
            "password": case["password"],
        })
        if case["expect_success"]:
            assert_common_success(resp)
        else:
            assert_common_failure(resp)

    @pytest.mark.p1
    @pytest.mark.api_login
    @allure.title("密码错误返回 401")
    def test_login_wrong_password(self):
        resp = api_client.post("/api/login", json={
            "username": "13800138000",
            "password": "wrong_pwd",
        })
        assert_common_failure(resp, expected_http=401)

    @pytest.mark.p1
    @pytest.mark.api_login
    @allure.title("登录后 token 自动注入后续请求")
    def test_token_auto_injected(self, api_auth):
        """api_auth fixture 已在 session 级登录一次并注入 token"""
        resp = api_client.get("/api/user/info")
        assert_common_success(resp)