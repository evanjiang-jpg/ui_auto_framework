# -*- coding: utf-8 -*-
"""
API 测试框架 fixtures

与 plugin/fixtures.py（UI fixtures）的关系：
  - UI fixtures 提供 browser / auth（UI登录）/ api_login（接口登录辅助UI）/ db
  - API fixtures 提供 api_client（请求客户端）/ api_auth（纯接口认证）/ api_db / api_data
  - 两者共用 db_client（common/db/db_client.py），数据库是中立的

fixtures scope 从窄到宽排列，避免 ScopeMismatch：
    api_api_setup(function, autouse=True)  —— 用例前后清理 context
    api_auth(session)                       —— 会话级登录态
    api_client(session)                     —— 会话级请求客户端
    api_db(session) -> api_db_assert(function)
"""
import pytest

from common.env_manager import config
from common.global_context import context
from common.logger import logger
from common.db import db_client, DatabaseAsserter
from api.api_client import api_client as _api_client_instance


# ======================================================================
# 上下文：每条 API 用例前后清理
# ======================================================================
@pytest.fixture(autouse=True)
def api_clean_context():
    context.clear()
    yield
    context.clear()


# ======================================================================
# API 客户端：session 级，整个会话复用同一个
# ======================================================================
@pytest.fixture(scope="session")
def api_client():
    """API 测试请求客户端（单例）"""
    return _api_client_instance


# ======================================================================
# API 认证：session 级，会话开始时登录一次
# ======================================================================
@pytest.fixture(scope="session")
def api_auth():
    """API 会话级认证：自动用公共账号登录一次并缓存 token

    用法::
        def test_xxx(api_client, api_auth):
            # token 已自动注入 api_client，直接请求即可
            resp = api_client.get("/api/user/info")
    """
    username = config.get("common_user")
    password = config.get("common_pwd")
    if not username or not password:
        logger.warning("公共账号未配置，api_auth fixture 跳过登录")
        _api_client_instance.clear_auth()
        yield None
        return

    try:
        token = _api_client_instance.login(username, password)
        logger.info(f"API 会话级登录完成，token={token}")
    except Exception as e:
        logger.warning(f"API 登录失败（用例可自行登录）: {e}")
        token = None

    yield token


# ======================================================================
# API 造数 + 自动清理
# ======================================================================
@pytest.fixture(scope="function")
def api_api_setup(api_client, api_auth):
    """API 用例前置造数 + 后置清理

    用法::
        def test_create_user(api_client, api_api_setup):
            user = api_api_setup.create_user()
            # 自动清理
    """
    created = []

    class _Setup:
        @staticmethod
        def create_user(**kwargs):
            from api.data_builder import DataBuilder
            body = DataBuilder.build_user(**kwargs)
            resp = api_client.post("/api/user/create", json=body)
            resp.assert_status(200)
            user = resp.json().get("data", {}) or {}
            if user.get("id"):
                created.append(("user", user["id"]))
            logger.info(f"[API-SETUP] 创建用户 id={user.get('id')}")
            return user

        @staticmethod
        def create_order(user_id, product_id=1, **kwargs):
            from api.data_builder import DataBuilder
            body = DataBuilder.build_order(user_id, product_id, **kwargs)
            resp = api_client.post("/api/order/create", json=body)
            resp.assert_status(200)
            order = resp.json().get("data", {}) or {}
            if order.get("id"):
                created.append(("order", order["id"]))
            logger.info(f"[API-SETUP] 创建订单 id={order.get('id')}")
            return order

    yield _Setup()

    for res_type, res_id in reversed(created):
        try:
            if res_type == "user":
                api_client.delete(f"/api/user/{res_id}")
            else:
                api_client.delete(f"/api/order/{res_id}")
            logger.info(f"[API-TEARDOWN] 清理 {res_type} id={res_id}")
        except Exception as e:
            logger.warning(f"[API-TEARDOWN] 清理 {res_type} id={res_id} 失败: {e}")


# ======================================================================
# API 数据库（与 UI 共用 db_client）
# ======================================================================
@pytest.fixture(scope="session")
def api_db():
    """API 测试用数据库连接（与 UI 共用同一个 db_client 单例）"""
    db_client.connect()
    if db_client.is_sqlite:
        try:
            db_client.executescript_file("data/schema.sql")
        except Exception as e:
            logger.warning(f"API sqlite 表结构初始化失败: {e}")
    yield db_client


@pytest.fixture(scope="function")
def api_db_assert(api_db):
    """API 测试数据库断言器"""
    return DatabaseAsserter(api_db)