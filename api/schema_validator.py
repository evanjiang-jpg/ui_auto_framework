# -*- coding: utf-8 -*-
"""
接口 Schema 校验 —— 可选的契约测试能力

依赖: pip install jsonschema（未安装时自动降级为轻量校验）

用途:
  - 对响应做完整 JSON Schema 校验（类型、必填、枚举、长度约束）
  - 校验失败时给出精确的路径信息，定位极快
"""
from typing import Any, Dict, Optional

from common.logger import get_logger

logger = get_logger("api_test")

_jsonschema_available = False
try:
    import jsonschema
    _jsonschema_available = True
except ImportError:
    logger.debug("jsonschema 未安装，schema 校验将使用轻量版断言（api/assertion.py）")


def validate_with_jsonschema(instance: Any, schema: Dict[str, Any]) -> Optional[str]:
    """使用 jsonschema 做严格校验，返回错误信息；通过返回 None

    若 jsonschema 未安装，自动降级为断言版（api.assertion.assert_response_schema）
    """
    if not _jsonschema_available:
        from api.assertion import _validate_schema
        try:
            _validate_schema(instance, schema)
            return None
        except AssertionError as e:
            return str(e)

    try:
        jsonschema.validate(instance=instance, schema=schema)
        return None
    except jsonschema.ValidationError as e:
        path = ".".join(str(p) for p in e.absolute_path) or "root"
        return f"Schema 校验失败 @ {path}: {e.message}"