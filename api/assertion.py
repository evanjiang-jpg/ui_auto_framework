# -*- coding: utf-8 -*-
"""
API 专属断言工具

与 common/db/assertion.py 的关系：
  - 那是数据库断言，用于 UI 用例的「接口调用后查库校验」
  - 这里是纯 API 响应断言，封装了常见接口测试断言场景

所有函数都是 pytest-compatible（失败抛 AssertionError）。
"""
import json
from typing import Any, Callable, Dict, List, Optional, Union

from api.api_client import ResponseWrapper
from common.logger import get_logger

logger = get_logger("api_test")


class APIAssertionError(AssertionError):
    """API 断言专用异常，附带请求上下文方便定位"""

    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None):
        self.context = context or {}
        ctx_str = ""
        if context:
            ctx_str = "\n" + "\n".join(f"  {k}: {v}" for k, v in context.items())
        super().__init__(f"{message}{ctx_str}")


def assert_common_success(resp: ResponseWrapper, code_field: str = "code",
                          expected_code: Any = 0, msg_field: str = "message") -> None:
    """通用「业务成功」断言：状态码 200 + 业务码匹配

    覆盖绝大多数后端接口的响应规范：{code: 0, message: "success", data: {...}}
    """
    resp.assert_status(200)
    body = resp.json()
    actual_code = _dig(body, code_field)
    assert actual_code == expected_code, (
        f"业务码断言失败：期望 {expected_code}，实际 {actual_code}\n"
        f"消息: {_dig(body, msg_field)}"
    )


def assert_common_failure(resp: ResponseWrapper, expected_http: int = 400,
                          code_field: str = "code", expected_code: Optional[Any] = None) -> None:
    """通用「业务失败」断言：非 2xx 或业务码非成功"""
    if expected_code is not None:
        body = resp.json()
        actual_code = _dig(body, code_field)
        assert actual_code == expected_code, (
            f"失败场景业务码断言失败：期望 {expected_code}，实际 {actual_code}"
        )
    else:
        resp.assert_status(expected_http)


def assert_response_schema(resp: ResponseWrapper, schema: Dict[str, Any]) -> None:
    """简单的 schema 结构校验（无 jsonschema 依赖的轻量版）

    schema 格式：
        {
            "type": "object",           # object | array | string | number | boolean | null
            "required": ["code", "data"],
            "properties": {
                "code": {"type": "number"},
                "data": {"type": "object", "properties": {"id": {"type": "number"}}}
            }
        }
    """
    _validate_schema(resp.json(), schema, path="root")


def assert_json_match(resp: ResponseWrapper, expected: Any,
                      comparator: Optional[Callable[[Any, Any], bool]] = None) -> None:
    """整个 JSON 响应匹配"""
    actual = resp.json()
    compare = comparator or (lambda a, e: a == e)
    assert compare(actual, expected), (
        f"JSON 整体匹配失败：期望 {expected!r}，实际 {actual!r}"
    )


def assert_list_non_empty(resp: ResponseWrapper, path: str = "data") -> List[Any]:
    """断言某个路径下是非空列表，同时返回该列表供后续断言使用"""
    data = resp.json()
    lst = _dig(data, path)
    assert isinstance(lst, list) and len(lst) > 0, (
        f"列表非空断言失败：路径 {path}，实际 {lst}"
    )
    return lst


def assert_field_in_list(resp: ResponseWrapper, list_path: str, field: str,
                         expected_value: Any) -> None:
    """断言列表中存在某条记录的指定字段值等于期望值"""
    data = resp.json()
    lst = _dig(data, list_path)
    assert isinstance(lst, list), f"路径 {list_path} 不是列表: {type(lst)}"
    found = any(item.get(field) == expected_value for item in lst if isinstance(item, dict))
    assert found, (
        f"列表字段断言失败：在 {list_path} 中找不到 {field}={expected_value!r} 的记录"
    )


def assert_no_duplicates(resp: ResponseWrapper, list_path: str, field: str) -> None:
    """断言列表中某字段无重复值"""
    data = resp.json()
    lst = _dig(data, list_path)
    values = [item.get(field) for item in lst if isinstance(item, dict)]
    dupes = [v for v in values if values.count(v) > 1]
    assert not dupes, f"列表去重断言失败：{field} 存在重复值 {set(dupes)}"


def _validate_schema(value: Any, schema: Dict[str, Any], path: str = "root") -> None:
    """递归 schema 校验（轻量版，够用即可）"""
    expected_type = schema.get("type")
    if expected_type:
        type_map = {
            "object": dict, "array": list, "string": str,
            "number": (int, float), "integer": int, "boolean": bool, "null": type(None),
        }
        py_type = type_map.get(expected_type)
        assert py_type is not None, f"未知 schema type: {expected_type}"
        assert isinstance(value, py_type), (
            f"Schema 类型校验失败：{path} 期望 {expected_type}，实际 {type(value).__name__}"
        )

    if expected_type == "object":
        required = schema.get("required", [])
        for req in required:
            assert req in value, f"Schema 必填字段缺失：{path}.{req}"
        props = schema.get("properties", {})
        for key, sub_schema in props.items():
            if key in value:
                _validate_schema(value[key], sub_schema, f"{path}.{key}")

    if expected_type == "array" and "items" in schema:
        items_schema = schema["items"]
        if isinstance(items_schema, dict):
            for i, item in enumerate(value):
                _validate_schema(item, items_schema, f"{path}[{i}]")


def _dig(data: Any, path: str) -> Any:
    current = data
    for part in path.split("."):
        if part.isdigit():
            current = current[int(part)]
        else:
            current = current[part]
    return current