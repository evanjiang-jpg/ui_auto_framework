# -*- coding: utf-8 -*-
"""
API 与 UI 框架分离说明 —— 这个文件展示「如何切换 Mock 与真实后端」

复用点（来自 common/）：
  · common/env_manager  —— 多环境配置
  · common/global_context —— 跨用例上下文
  · common/retry         —— 指数退避重试

API 专属：
  · api/api_client.py  —— API 测试请求客户端
  · api/assertion.py   —— API 响应断言
  · api_plugin/*       —— API 专属 pytest 插件
  · api_testcases/*    —— API 测试用例（与 testcases/ 分离）
"""
import allure
import pytest

from api.api_client import api_client, BearerTokenAuth
from api.assertion import assert_common_success
from api.data_builder import DataBuilder


@pytest.mark.api_smoke
@allure.epic("API 自动化测试框架")
@allure.feature("框架完整性验证")
class TestApiFrameworkSanity:

    @allure.title("链式断言示例")
    def test_chain_assertion(self):
        resp = api_client.get("/api/health")
        resp.assert_status(200).assert_response_time_lt(500)

    @allure.title("DataBuilder 造数示例")
    def test_data_builder(self):
        user_body = DataBuilder.build_user(username="api_demo")
        assert "username" in user_body
        assert "password" in user_body
        assert len(user_body["username"]) > 0

    @allure.title("响应时间断言")
    def test_response_time(self):
        resp = api_client.get("/api/health")
        assert resp.elapsed_ms < 1000, f"响应太慢: {resp.elapsed_ms:.0f}ms"