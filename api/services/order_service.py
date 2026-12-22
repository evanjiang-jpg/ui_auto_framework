# -*- coding: utf-8 -*-
"""
订单接口 Service
"""
from typing import Any, Dict, List

from api.services.base_service import BaseService


class OrderService(BaseService):
    PATH_PREFIX = "/api/order"

    def create(self, user_id: Any, product_id: Any, amount: float, quantity: int = 1,
               **overrides) -> Dict[str, Any]:
        body = {
            "user_id": user_id,
            "product_id": product_id,
            "amount": amount,
            "quantity": quantity,
        }
        body.update(overrides)
        resp = self.post("", json=body)
        resp.assert_status(200)
        return self.data(resp) or {}

    def get(self, order_id: Any) -> Dict[str, Any]:
        resp = super().get(f"/{order_id}")
        resp.assert_status(200)
        return self.data(resp) or {}

    def list_by_user(self, user_id: Any, page: int = 1, size: int = 10) -> List[Dict[str, Any]]:
        resp = super().get("", params={"user_id": user_id, "page": page, "size": size})
        resp.assert_status(200)
        data = self.data(resp) or {}
        return data.get("list", []) if isinstance(data, dict) else []

    def pay(self, order_id: Any, pay_method: str = "alipay") -> Dict[str, Any]:
        resp = self.post(f"/{order_id}/pay", json={"method": pay_method})
        resp.assert_status(200)
        return self.data(resp) or {}

    def cancel(self, order_id: Any) -> bool:
        resp = self.post(f"/{order_id}/cancel")
        return resp.status_code == 200