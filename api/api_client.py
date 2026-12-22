# -*- coding: utf-8 -*-
"""
API 测试专用客户端

与 common/api_client.py 的关系：
  - common/api_client 是 UI 框架的「接口前置/后置工具」，设计偏向辅助 UI 测试
  - api/api_client 是 API 测试框架的核心请求客户端，提供：
      · ResponseWrapper  响应包装器，内置链式断言
      · 认证策略注入      Bearer / Basic / OAuth2 / Cookie 可插拔
      · 请求/响应拦截器   方便统一埋点、脱敏、重放
      · 重试机制          与 common/retry 对接

复用策略：
  底层复用 requests.Session + common/env_manager 的配置读取，
  上层独立扩展断言和策略，避免与 UI 逻辑耦合。
"""
import json
import time
from typing import Any, Callable, Dict, List, Optional, Type, Union

import requests

from common.env_manager import config
from common.global_context import context
from common.logger import get_logger
from common.retry import retry_call

logger = get_logger("api_test")

TOKEN_CONTEXT_KEY = "api_test_token"


class AuthStrategy:
    """认证策略基类 —— 新认证方式继承此类并实现 apply"""

    def apply(self, headers: Dict[str, Any], session: requests.Session) -> None:
        raise NotImplementedError


class BearerTokenAuth(AuthStrategy):
    """Bearer Token 认证"""

    def __init__(self, token_getter: Callable[[], str]):
        self._getter = token_getter

    def apply(self, headers: Dict[str, Any], session: requests.Session) -> None:
        token = self._getter()
        if token:
            headers["Authorization"] = f"Bearer {token}"


class BasicAuth(AuthStrategy):
    """Basic Auth 认证"""

    def __init__(self, username: str, password: str):
        from requests.auth import HTTPBasicAuth
        self._auth = HTTPBasicAuth(username, password)

    def apply(self, headers: Dict[str, Any], session: requests.Session) -> None:
        pass

    def get_requests_auth(self) -> "HTTPBasicAuth":
        return self._auth


class CookieAuth(AuthStrategy):
    """Cookie 认证：用接口登录拿到 cookies 后注入 session"""

    def __init__(self, login_url: str, username: str, password: str,
                 username_field: str = "username", password_field: str = "password"):
        self._login_url = login_url
        self._username = username
        self._password = password
        self._user_field = username_field
        self._pwd_field = password_field
        self._logged_in = False

    def apply(self, headers: Dict[str, Any], session: requests.Session) -> None:
        if not self._logged_in:
            resp = session.post(self._login_url, json={
                self._user_field: self._username,
                self._pwd_field: self._password,
            })
            if resp.status_code == 200:
                self._logged_in = True
                logger.info(f"CookieAuth 登录成功")
            else:
                logger.warning(f"CookieAuth 登录失败: {resp.status_code}")


class ResponseWrapper:
    """响应包装器 —— 把 requests.Response 包一层，提供链式断言

    用法:
        resp = api.get("/api/user/1")
        resp.assert_status(200).assert_json_field("code", 0).assert_response_time_lt(500)
    """

    def __init__(self, raw: requests.Response):
        self.raw = raw
        self.status_code = raw.status_code
        self.elapsed_ms = raw.elapsed.total_seconds() * 1000
        self._json_cache: Optional[Any] = None

    @property
    def headers(self) -> Dict[str, str]:
        return dict(self.raw.headers)

    @property
    def text(self) -> str:
        return self.raw.text

    def json(self) -> Any:
        if self._json_cache is None:
            self._json_cache = self.raw.json()
        return self._json_cache

    def assert_status(self, expected: Union[int, List[int]]) -> "ResponseWrapper":
        codes = [expected] if isinstance(expected, int) else expected
        assert self.status_code in codes, (
            f"状态码断言失败：期望 {codes}，实际 {self.status_code}\n"
            f"URL: {self.raw.url}\n响应: {self.raw.text[:500]}"
        )
        return self

    def assert_status_not(self, code: int) -> "ResponseWrapper":
        assert self.status_code != code, (
            f"状态码断言失败：期望不是 {code}，实际是 {self.status_code}\n"
            f"URL: {self.raw.url}"
        )
        return self

    def assert_json_field(self, path: str, expected: Any, comparator: Optional[Callable] = None) -> "ResponseWrapper":
        data = self.json()
        actual = self._dig(data, path)
        if comparator is not None:
            compare = comparator
            matched = compare(actual, expected)
        elif callable(expected):
            matched = expected(actual)
        else:
            matched = actual == expected
        assert matched, (
            f"JSON 字段断言失败：路径 {path}，期望 {expected!r}，实际 {actual!r}\n"
            f"URL: {self.raw.url}"
        )
        return self

    def assert_json_field_exists(self, path: str) -> "ResponseWrapper":
        data = self.json()
        self._dig(data, path)
        return self

    def assert_json_field_not_exists(self, path: str) -> "ResponseWrapper":
        data = self.json()
        try:
            self._dig(data, path)
            assert False, f"JSON 字段应不存在但存在：{path}\nURL: {self.raw.url}"
        except (KeyError, IndexError, TypeError):
            pass
        return self

    def assert_json_type(self, path: str, expected_type: Type) -> "ResponseWrapper":
        data = self.json()
        actual = self._dig(data, path)
        assert isinstance(actual, expected_type), (
            f"JSON 类型断言失败：路径 {path}，期望 {expected_type}，实际 {type(actual)}\n"
            f"URL: {self.raw.url}"
        )
        return self

    def assert_json_list_length(self, path: str, length: int) -> "ResponseWrapper":
        data = self.json()
        actual = self._dig(data, path)
        assert isinstance(actual, list) and len(actual) == length, (
            f"JSON 列表长度断言失败：路径 {path}，期望长度 {length}，实际 {actual}\n"
            f"URL: {self.raw.url}"
        )
        return self

    def assert_response_time_lt(self, ms: float) -> "ResponseWrapper":
        assert self.elapsed_ms < ms, (
            f"响应时间断言失败：期望 < {ms}ms，实际 {self.elapsed_ms:.2f}ms\n"
            f"URL: {self.raw.url}"
        )
        return self

    def assert_header_exists(self, name: str) -> "ResponseWrapper":
        assert name in self.raw.headers, (
            f"响应头断言失败：期望存在 {name}\nURL: {self.raw.url}"
        )
        return self

    @staticmethod
    def _dig(data: Any, path: str) -> Any:
        """点分路径取嵌套值：'data.list.0.name' -> data['data']['list'][0]['name']"""
        current = data
        for part in path.split("."):
            if part.isdigit():
                current = current[int(part)]
            else:
                current = current[part]
        return current


class APITestClient:
    """API 测试客户端 —— 单例，内置 requests.Session + 认证策略 + 重试 + 拦截器"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            instance = super().__new__(cls)
            instance._session = requests.Session()
            instance._auth_strategies: List[AuthStrategy] = []
            instance._request_interceptors: List[Callable] = []
            instance._response_interceptors: List[Callable] = []
            cls._instance = instance
        return cls._instance

    # ------------------------------------------------------------------
    # 配置注入
    # ------------------------------------------------------------------
    @staticmethod
    def _base_url() -> str:
        return config.get("api_base_url") or config.get("base_url", "")

    @staticmethod
    def _timeout() -> int:
        return config.get("api_timeout", 10)

    def _build_url(self, path: str) -> str:
        if path.startswith(("http://", "https://")):
            return path
        return f"{self._base_url().rstrip('/')}/{path.lstrip('/')}"

    # ------------------------------------------------------------------
    # 认证策略管理
    # ------------------------------------------------------------------
    def add_auth(self, strategy: AuthStrategy) -> None:
        self._auth_strategies.append(strategy)

    def clear_auth(self) -> None:
        self._auth_strategies.clear()

    def set_bearer_token(self, token: str) -> None:
        context.set(TOKEN_CONTEXT_KEY, token)
        self._session.headers.update({"Authorization": f"Bearer {token}"})

    # ------------------------------------------------------------------
    # 拦截器注册
    # ------------------------------------------------------------------
    def add_request_interceptor(self, fn: Callable) -> None:
        self._request_interceptors.append(fn)

    def add_response_interceptor(self, fn: Callable) -> None:
        self._response_interceptors.append(fn)

    # ------------------------------------------------------------------
    # 核心请求
    # ------------------------------------------------------------------
    def request(self, method: str, path: str, **kwargs) -> ResponseWrapper:
        url = self._build_url(path)
        kwargs.setdefault("timeout", self._timeout())
        headers = kwargs.pop("headers", {}) or {}

        for strategy in self._auth_strategies:
            if isinstance(strategy, BasicAuth):
                kwargs["auth"] = strategy.get_requests_auth()
            else:
                strategy.apply(headers, self._session)

        for interceptor in self._request_interceptors:
            interceptor(method, url, headers, kwargs)

        self._log_request(method, url, headers, kwargs)

        if config.get("api_mock", False):
            from common.mock_api import mock_request
            response = mock_request(method, url, kwargs.get("json"))
        else:
            max_retries = int(config.get("api_retry_times", 2))
            response = retry_call(
                self._do_request, method, url, headers, kwargs,
                attempts=max_retries,
                delay=1.0,
                exceptions=(requests.ConnectionError, requests.Timeout, requests.HTTPError),
                on_retry=lambda n, e: logger.warning(f"请求第 {n} 次重试: {method} {url} - {e}"),
            )

        wrapper = ResponseWrapper(response)

        for interceptor in self._response_interceptors:
            interceptor(wrapper)

        self._log_response(wrapper)
        return wrapper

    def _do_request(self, method, url, headers, kwargs) -> requests.Response:
        return self._session.request(method, url, headers=headers, **kwargs)

    def get(self, path: str, **kwargs) -> ResponseWrapper:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> ResponseWrapper:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs) -> ResponseWrapper:
        return self.request("PUT", path, **kwargs)

    def delete(self, path: str, **kwargs) -> ResponseWrapper:
        return self.request("DELETE", path, **kwargs)

    def patch(self, path: str, **kwargs) -> ResponseWrapper:
        return self.request("PATCH", path, **kwargs)

    # ------------------------------------------------------------------
    # 便捷方法
    # ------------------------------------------------------------------
    def login(self, username: str, password: str, login_path: str = "/api/login",
              token_field: str = "data.token") -> str:
        """接口登录并自动注入 Bearer token

        :param token_field: 响应 JSON 中 token 的点分路径，如 'data.token' 或 'token'
        """
        resp = self.post(login_path, json={"username": username, "password": password})
        if resp.status_code != 200:
            raise RuntimeError(f"接口登录失败：{resp.status_code} {resp.text}")
        token = resp._dig(resp.json(), token_field)
        if token:
            self.set_bearer_token(token)
        return token

    # ------------------------------------------------------------------
    # 日志
    # ------------------------------------------------------------------
    @staticmethod
    def _log_request(method: str, url: str, headers: Dict, kwargs: Dict) -> None:
        safe_headers = {k: v for k, v in headers.items() if k.lower() not in ("authorization", "cookie")}
        logger.debug(f"[API-REQ] {method.upper()} {url}")
        if safe_headers:
            logger.debug(f"  headers: {json.dumps(safe_headers, ensure_ascii=False)}")
        if kwargs.get("params"):
            logger.debug(f"  params: {kwargs['params']}")
        if kwargs.get("json"):
            logger.debug(f"  body: {json.dumps(kwargs['json'], ensure_ascii=False)[:500]}")

    @staticmethod
    def _log_response(wrapper: ResponseWrapper) -> None:
        logger.debug(
            f"[API-RES] {wrapper.status_code} {wrapper.elapsed_ms:.0f}ms"
        )
        try:
            logger.debug(f"  resp: {json.dumps(wrapper.json(), ensure_ascii=False)[:500]}")
        except Exception:
            logger.debug(f"  resp: {wrapper.text[:500]}")


api_client = APITestClient()