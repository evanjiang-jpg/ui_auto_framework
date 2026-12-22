# -*- coding: utf-8 -*-
"""
API 测试框架专用 pytest hooks

与 plugin/hooks_tags.py、plugin/hooks_screenshot.py 的关系：
  - UI 的 hooks 负责自动打标签、失败截图
  - API 的 hooks 负责注册专属 markers、响应体 Allure 附件
"""
import json
import pytest

from common.logger import get_logger

logger = get_logger("api_test")


def pytest_configure(config):
    """注册 API 框架专用 markers

    注意：UI 框架的根 pytest.ini 已注册 smoke / p0 / p1 / p2 等通用标记，
    这里只注册 API 专属的（api_*），避免重复注册报错。
    """
    extra_markers = [
        "api_smoke: API 冒烟用例（核心主流程）",
        "api_contract: API 契约测试（Schema 校验）",
        "api_perf: API 性能/压测",
        "api_regression: API 回归测试",
        "api_login: API 登录模块",
        "api_user: API 用户模块",
        "api_order: API 订单模块",
        "api_payment: API 支付模块",
    ]
    for m in extra_markers:
        try:
            config.addinivalue_line("markers", m)
        except Exception:
            pass


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """把 API 断言异常里的 context 信息附到 Allure 附件里"""
    outcome = yield
    report = outcome.get_result()

    if report.failed and call.excinfo:
        try:
            exc = call.excinfo.value
            if hasattr(exc, "context") and exc.context:
                import allure
                allure.attach(
                    json.dumps(exc.context, ensure_ascii=False, indent=2),
                    name="API 断言上下文",
                    attachment_type=allure.attachment_type.JSON,
                )
        except Exception:
            pass