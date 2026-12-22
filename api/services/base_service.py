# -*- coding: utf-8 -*-
"""
Service Object 基类

UI 框架里 BasePage 是 PO 基类，封装 selenium 的通用能力；
API 框架里 BaseService 是 Service Object 基类，封装 requests 的通用能力。

职责：
  1. 持有 api_client 单例（请求客户端 + 认证策略）
  2. 提供快捷请求方法：get / post / put / delete / patch
  3. 提供统一响应解析：success() / fail() / biz_code() / data()
  4. 自动处理 API 框架的 mock / 重试 / 超时 等基础设施

子类（业务 Service）只需：
  · 定义 PATH_PREFIX（接口路径前缀）
  · 写业务语义方法（do_login / query_order / ...）
  · 返回业务对象（token / User / Order 等）

用例层（api_testcases/）只依赖业务 Service，不出现任何接口路径和原始 dict。
"""
from typing import Any, Dict, List, Optional, Tuple

from api.api_client import api_client, ResponseWrapper
from api.assertion import assert_common_success, assert_common_failure
from common.logger import get_logger

logger = get_logger("service")


class BaseService:
    """Service Object 基类"""

    PATH_PREFIX: str = ""

    def __init__(self, client=None):
        self.client = client or api_client

    # ------------------------------------------------------------------
    # 请求快捷方法 —— 自动拼接 PATH_PREFIX
    # ------------------------------------------------------------------
    def _url(self, path: str = "") -> str:
        if path.startswith(("http://", "https://")):
            return path
        prefix = self.PATH_PREFIX.rstrip("/")
        if not path:
            return prefix or "/"
        return f"{prefix}/{path.lstrip('/')}" if prefix else path

    def get(self, path: str = "", **kwargs) -> ResponseWrapper:
        return self.client.get(self._url(path), **kwargs)

    def post(self, path: str = "", **kwargs) -> ResponseWrapper:
        return self.client.post(self._url(path), **kwargs)

    def put(self, path: str = "", **kwargs) -> ResponseWrapper:
        return self.client.put(self._url(path), **kwargs)

    def delete(self, path: str = "", **kwargs) -> ResponseWrapper:
        return self.client.delete(self._url(path), **kwargs)

    def patch(self, path: str = "", **kwargs) -> ResponseWrapper:
        return self.client.patch(self._url(path), **kwargs)

    # ------------------------------------------------------------------
    # 统一响应解析
    # 假设标准响应结构：{code: 0, message: "...", data: {...}}
    # ------------------------------------------------------------------
    @staticmethod
    def success(resp: ResponseWrapper, expected_code: int = 0) -> bool:
        return resp.status_code == 200 and resp.json().get("code") == expected_code

    @staticmethod
    def fail(resp: ResponseWrapper) -> bool:
        return resp.status_code != 200 or resp.json().get("code") != 0

    @staticmethod
    def biz_code(resp: ResponseWrapper) -> Any:
        return resp.json().get("code")

    @staticmethod
    def biz_msg(resp: ResponseWrapper) -> str:
        return resp.json().get("message", "")

    @staticmethod
    def data(resp: ResponseWrapper) -> Any:
        return resp.json().get("data")

    @staticmethod
    def assert_success(resp: ResponseWrapper) -> "BaseService":
        assert_common_success(resp)
        return BaseService()

    @staticmethod
    def assert_failure(resp: ResponseWrapper) -> "BaseService":
        assert_common_failure(resp)
        return BaseService()