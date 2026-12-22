# -*- coding: utf-8 -*-
"""
API 专属 pytest 插件层

与 plugin/（UI 插件）的关系：
  - plugin/ 注册到 conftest.py，为 UI 测试提供 fixtures 和 hooks
  - api_plugin/ 注册到 api_testcases/conftest.py，为 API 测试提供 fixtures 和 hooks
  - 两者共用 common/ 下的基础设施（env_manager、logger、notifier 等）

插件层只负责「pytest 生命周期钩子 + fixtures 注入」，
具体业务实现都在 api/ 核心库中，保持插件层轻量。
"""