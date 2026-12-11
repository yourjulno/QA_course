from uuid import uuid4

import allure
import pytest
from jsonschema import FormatChecker, validate

from data.orders import INVALID_ORDERS, invalid_order, valid_order
from data.schemas import ERROR_SCHEMA, ORDER_SCHEMA, SUMMARY_SCHEMA


def check_json(response, status, schema):
    assert response.status_code == status, response.text
    assert "application/json" in response.headers["Content-Type"]
    body = response.json()
    validate(body, schema, format_checker=FormatChecker())
    return body


def check_error(response, status, path):
    body = check_json(response, status, ERROR_SCHEMA)
    assert body["status"] == status
    assert body["path"] == path
    assert body["error"] == {400: "Bad Request", 404: "Not Found", 409: "Conflict"}[status]
    return body


@allure.title("Создание заказа и расчёт стоимости")
def test_create_order(create_order):
    response = create_order()
    body = check_json(response, 201, ORDER_SCHEMA)
    assert response.headers["Location"] == f"/orders/{body['id']}"
    assert body["address"] == valid_order()["address"]
    assert body["items"] == valid_order()["items"]
    assert body["status"] == "CREATED"
    assert body["totalAmount"] == 32
    assert body["deliveryZone"] == "CENTER"
    assert body["cancellationReason"] is None


@allure.title("Стоимость пиццы размера {size}")
@pytest.mark.parametrize("size, price", [("SMALL", 8), ("MEDIUM", 10), ("LARGE", 12)])
def test_prices(create_order, size, price):
    payload = valid_order()
    payload["items"] = [{"name": "Margherita", "size": size, "qty": 3}]
    body = check_json(create_order(payload), 201, ORDER_SCHEMA)
    assert body["totalAmount"] == price * 3


@allure.title("Зона доставки для индекса {postcode}")
@pytest.mark.parametrize("postcode, zone", [("1012", "CENTER"), ("1100", "CENTER"), ("2000", "OUTSKIRTS")])
def test_delivery_zone(create_order, postcode, zone):
    payload = valid_order()
    payload["address"]["postcode"] = postcode
    assert check_json(create_order(payload), 201, ORDER_SCHEMA)["deliveryZone"] == zone


@allure.title("Получение созданного заказа")
def test_get_order(api, create_order):
    created = create_order().json()
    body = check_json(api.get_order(created["id"]), 200, ORDER_SCHEMA)
    assert body == created


@allure.title("Созданный заказ есть в списке")
def test_list_orders(api, create_order):
    created = create_order().json()
    body = check_json(api.list_orders(), 200, SUMMARY_SCHEMA)
    summary = next(item for item in body if item["id"] == created["id"])
    assert summary == {key: created[key] for key in summary}


@allure.title("Полный цикл статусов заказа")
def test_status_flow(api, create_order):
    created = create_order().json()
    for status in ["PAID", "COOKING", "OUT_FOR_DELIVERY", "DELIVERED"]:
        body = check_json(api.change_status(created["id"], status), 200, ORDER_SCHEMA)
        assert body == {**created, "status": status}
        assert check_json(api.get_order(created["id"]), 200, ORDER_SCHEMA) == body


@allure.title("Некорректное поле заказа: {path}, значение: {value}")
@pytest.mark.parametrize("path, value, message", INVALID_ORDERS)
def test_invalid_order(api, path, value, message):
    body = check_error(api.create_order(invalid_order(path, value)), 400, "/orders")
    assert message in body["message"]


@allure.title("Неизвестный или пустой статус: {status}")
@pytest.mark.parametrize("status", [
    "UNKNOWN",
    "",
    pytest.param(None, marks=pytest.mark.xfail(
        strict=True,
        reason="Баг приложения: status=null возвращает 500 вместо 400",
        raises=AssertionError,
    )),
])
def test_invalid_status(api, create_order, status):
    created = create_order().json()
    check_error(api.change_status(created["id"], status), 400, f"/orders/{created['id']}/status")
    assert check_json(api.get_order(created["id"]), 200, ORDER_SCHEMA) == created


@allure.title("Нельзя перейти из CREATED сразу в DELIVERED")
def test_forbidden_transition(api, create_order):
    created = create_order().json()
    check_error(api.change_status(created["id"], "DELIVERED"), 409, f"/orders/{created['id']}/status")
    assert check_json(api.get_order(created["id"]), 200, ORDER_SCHEMA) == created


@allure.title("Несуществующий заказ: {operation}")
@pytest.mark.parametrize("operation", ["get", "status", "cancel", "remove"])
def test_missing_order(api, operation):
    order_id = str(uuid4())
    if operation == "get":
        response = api.get_order(order_id)
    elif operation == "status":
        response = api.change_status(order_id, "PAID")
    elif operation == "cancel":
        response = api.cancel_order(order_id, "Ошибка")
    else:
        response = api.remove_order(order_id, "Ошибка")
    suffix = {"status": "/status", "remove": "/remove"}.get(operation, "")
    check_error(response, 404, f"/orders/{order_id}{suffix}")


@allure.title("Некорректный UUID заказа")
def test_invalid_id(api):
    check_error(api.get_order("not-a-uuid"), 400, "/orders/not-a-uuid")


@allure.title("Отмена заказа и повторная отмена с той же причиной")
def test_cancel_order(api, create_order):
    created = create_order().json()
    for _ in range(2):
        response = api.cancel_order(created["id"], "Ошибка в заказе")
        assert response.status_code == 204, response.text
        assert response.content == b""
    body = check_json(api.get_order(created["id"]), 200, ORDER_SCHEMA)
    assert body == {**created, "status": "CANCELLED", "cancellationReason": "Ошибка в заказе"}


@allure.title("Некорректная причина отмены")
@pytest.mark.parametrize("reason", [None, "", " ", "a" * 1001], ids=["missing", "empty", "blank", "too-long"])
def test_invalid_cancel_reason(api, create_order, reason):
    created = create_order().json()
    check_error(api.cancel_order(created["id"], reason), 400, f"/orders/{created['id']}")
    assert check_json(api.get_order(created["id"]), 200, ORDER_SCHEMA) == created


@allure.title("Удаление заказа и проверка отсутствия")
def test_remove_order(api, create_order):
    order_id = create_order().json()["id"]
    response = api.remove_order(order_id, "Тестовый заказ")
    assert response.status_code == 204, response.text
    assert response.content == b""
    check_error(api.get_order(order_id), 404, f"/orders/{order_id}")
    check_error(api.remove_order(order_id, "Тестовый заказ"), 404, f"/orders/{order_id}/remove")
