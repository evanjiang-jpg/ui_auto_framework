# -*- coding: utf-8 -*-
"""
API 测试框架 conftest —— 与 UI conftest.py 叠加加载

加载规则：
  pytest 会加载测试文件目录链上的所有 conftest.py。
  当 rootdir 是项目根、测试文件在 api_testcases/ 时，
  pytest 会依次加载：根 conftest.py → api_testcases/conftest.py。

这意味着：
  · 根 conftest 加载 UI 插件（plugin.options / plugin.fixtures / plugin.hooks_*）
  · 本文件加载 API 插件（api_plugin.*）
  · 两套插件叠加，fixtures 互不冲突（scope 隔离）

对比：如果跑 testcases/ 下的 UI 测试，pytest 只会加载根 conftest，
      不会加载本文件（因为不在 testcases/ 目录链上）。

抽离说明：
  若未来要把 API 框架独立成仓库，把 api/ + api_plugin/ + api_testcases/
  + run_api.py + common/ 的核心模块复制出去即可，
  然后根 conftest.py（UI 专属）和本文件都要调整。
"""
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

pytest_plugins = [
    "api_plugin.options",
    "api_plugin.fixtures",
    "api_plugin.hooks",
]