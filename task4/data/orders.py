def valid_order():
    return {
        "address": {
            "city": "Amsterdam", "street": "Damrak", "house": "1",
            "apartment": "12", "postcode": "1012",
        },
        "items": [
            {"name": "Margherita", "size": "MEDIUM", "qty": 2},
            {"name": "Pepperoni", "size": "LARGE", "qty": 1},
        ],
    }


INVALID_ORDERS = [
    ("items", [], "items must be non-empty"),
    ("items", None, "items must be non-empty"),
    ("address", None, "address.city must be non-blank"),
    ("address.city", "", "address.city must be non-blank"),
    ("address.postcode", " ", "address.postcode must be non-blank"),
    ("items.0.name", "", "item.name must be non-blank"),
    ("items.0.qty", 0, "item.qty must be > 0"),
    ("items.0.qty", -1, "item.qty must be > 0"),
    ("items.0.size", "HUGE", "Unknown size"),
]


def invalid_order(path, value):
    payload = valid_order()
    target = payload
    parts = path.split(".")
    for part in parts[:-1]:
        target = target[int(part)] if isinstance(target, list) else target[part]
    target[parts[-1]] = value
    return payload
