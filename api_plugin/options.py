# -*- coding: utf-8 -*-
"""
API 测试框架命令行参数

与 plugin/options.py（UI 参数）的关系：
  - UI 框架已注册 --env / --api-login / --db-init
  - API 框架**复用 --env**（不重复注册），只新增 API 专属参数

为什么不注册 --env：
  根 conftest.py（plugin.options）和 api_testcases/conftest.py（本文件）
  会叠加加载。pytest 的 argparse 不允许同名参数注册两次。
  所以 --env 只在 UI 的 plugin.options 里注册，本文件直接使用。
"""
import pytest


def pytest_addoption(parser):
    """仅注册 API 专属参数（--env 复用 UI 框架已注册的）"""
    group = parser.getgroup("api-framework", "API 自动化测试框架参数")

    group.addoption(
        "--api-schema",
        action="store_true",
        default=False,
        help="对响应做 JSON Schema 校验（需 pip install jsonschema）",
    )
    group.addoption(
        "--api-report-dir",
        action="store",
        default=None,
        help="API 测试 Allure 原始结果目录（默认 allure-results-api）",
    )


def pytest_configure(config):
    """API 框架无需再处理 --env，plugin.options 的 pytest_configure 已处理"""
    pass


def pytest_report_header(config):
    """在 pytest 报告头部展示 API 框架特有信息"""
    from common.env_manager import EnvManager
    schema_on = config.getoption("api_schema")
    return [
        f"API框架配置 -> {EnvManager().describe()}",
        f"API Schema校验 -> {'开启' if schema_on else '关闭'}",
    ]