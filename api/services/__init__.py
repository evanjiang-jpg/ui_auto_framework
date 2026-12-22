# -*- coding: utf-8 -*-
"""
Service Object 统一导出

用法:
  from api.services import LoginService, UserService, OrderService

Service 对象之间可以互相组合：
  class OrderService(BaseService):
      def quick_buy(self, user_id, product_id):
          # 调用 UserService 校验用户存在
          user = UserService().get(user_id)
          if not user:
              raise ValueError("用户不存在")
          return self.create(user_id, product_id, ...)
"""
from api.services.base_service import BaseService
from api.services.login_service import LoginService
from api.services.user_service import UserService
from api.services.order_service import OrderService

__all__ = [
    "BaseService",
    "LoginService",
    "UserService",
    "OrderService",
]