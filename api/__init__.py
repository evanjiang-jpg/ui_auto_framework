# -*- coding: utf-8 -*-
"""
API 自动化测试核心库

与 UI 框架的关系：
  - 共用 common/env_manager、common/logger、common/global_context 等基础设施
  - 不依赖任何 UI 组件（selenium、browser_factory、pages 等）
  - api_client.py 虽然复用了 common/api_client 的底层 requests.Session，
    但在此之上扩展了 API 测试专属能力（断言、Schema 校验、认证策略等）

抽离说明：
  若未来要独立成单独仓库，只需把 common/env_manager、common/logger、
  common/global_context、common/data_reader、common/retry 这几个通用模块
  一并复制出去即可，其余都是 API 框架自身的东西。
"""