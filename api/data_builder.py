# -*- coding: utf-8 -*-
"""
API 测试数据构造器（Factory 模式）

与 common/data_reader.py 的关系：
  - data_reader 负责「从文件读取数据」，偏向数据驱动用例的数据源
  - data_builder 负责「运行时动态造数据」，偏向接口前置造数和 Faker 随机数据

设计为类继承 + 静态工厂方法的混合模式，方便：
  - 简单场景直接调用 DataBuilder.user(...) 一行搞定
  - 复杂场景继承扩展自己的工厂方法
"""
import uuid
from typing import Any, Dict, Optional

try:
    import faker
    _faker = faker.Faker(locale="zh_CN")
    _faker_available = True
except ImportError:
    _faker_available = False

from common.logger import get_logger

logger = get_logger("api_test")


class DataBuilder:
    """测试数据构造基类 —— 所有工厂方法都是静态的，不依赖实例"""

    @staticmethod
    def random_phone() -> str:
        if _faker_available:
            return _faker.phone_number()
        prefixes = ["138", "139", "158", "159", "186", "187", "177", "178"]
        import random
        return random.choice(prefixes) + "".join(str(random.randint(0, 9)) for _ in range(8))

    @staticmethod
    def random_username(prefix: str = "test") -> str:
        return f"{prefix}_{uuid.uuid4().hex[:8]}"

    @staticmethod
    def random_email() -> str:
        if _faker_available:
            return _faker.email()
        return f"{uuid.uuid4().hex[:8]}@test.com"

    @staticmethod
    def random_id() -> str:
        return uuid.uuid4().hex

    @staticmethod
    def random_int(min_val: int = 1, max_val: int = 10000) -> int:
        import random
        return random.randint(min_val, max_val)

    @staticmethod
    def random_price(min_val: float = 0.01, max_val: float = 9999.99) -> float:
        import random
        return round(random.uniform(min_val, max_val), 2)

    @staticmethod
    def random_ip() -> str:
        import random
        return f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"

    @staticmethod
    def build_user(username: Optional[str] = None, password: str = "Test@123",
                   **overrides) -> Dict[str, Any]:
        """构造用户注册请求体"""
        data = {
            "username": username or DataBuilder.random_username(),
            "password": password,
            "phone": DataBuilder.random_phone(),
            "email": DataBuilder.random_email(),
        }
        data.update(overrides)
        return data

    @staticmethod
    def build_order(user_id: str, product_id: int = 1, **overrides) -> Dict[str, Any]:
        """构造订单创建请求体"""
        data = {
            "user_id": user_id,
            "product_id": product_id,
            "amount": DataBuilder.random_price(),
            "quantity": DataBuilder.random_int(1, 10),
        }
        data.update(overrides)
        return data


class UserBuilder(DataBuilder):
    """可继承的专用构造器，留作项目扩展用"""
    pass