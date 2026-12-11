import json

import allure
import requests

from config import BASE_URL, TIMEOUT


class ApiClient:
    def __init__(self):
        self.session = requests.Session()

    def request(self, method, path, **kwargs):
        with allure.step(f"{method} {path}"):
            allure.attach(json.dumps(kwargs, ensure_ascii=False), "Запрос", allure.attachment_type.JSON)
            response = self.session.request(method, BASE_URL + path, timeout=TIMEOUT, **kwargs)
            allure.attach(f"HTTP {response.status_code}\n{response.text}", "Ответ", allure.attachment_type.TEXT)
            return response

    def create_order(self, payload):
        return self.request("POST", "/orders", json=payload)

    def get_order(self, order_id):
        return self.request("GET", f"/orders/{order_id}")

    def list_orders(self):
        return self.request("GET", "/orders")

    def change_status(self, order_id, status):
        return self.request("PATCH", f"/orders/{order_id}/status", json={"status": status})

    def cancel_order(self, order_id, reason):
        params = {} if reason is None else {"reason": reason}
        return self.request("DELETE", f"/orders/{order_id}", params=params)

    def remove_order(self, order_id, reason):
        return self.request("DELETE", f"/orders/{order_id}/remove", params={"reason": reason})

    def close(self):
        self.session.close()
