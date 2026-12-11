STATUSES = ["CREATED", "PAID", "COOKING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"]

ORDER_SCHEMA = {
    "type": "object",
    "required": ["id", "address", "items", "status", "totalAmount", "currency", "deliveryZone", "cancellationReason"],
    "properties": {
        "id": {"type": "string", "format": "uuid"},
        "address": {
            "type": "object",
            "required": ["city", "street", "house", "apartment", "postcode"],
            "properties": {
                **{key: {"type": "string", "minLength": 1} for key in ["city", "street", "house", "postcode"]},
                "apartment": {"type": ["string", "null"]},
            },
        },
        "items": {
            "type": "array", "minItems": 1,
            "items": {
                "type": "object", "required": ["name", "size", "qty"],
                "properties": {
                    "name": {"type": "string", "minLength": 1},
                    "size": {"enum": ["SMALL", "MEDIUM", "LARGE"]},
                    "qty": {"type": "integer", "minimum": 1},
                },
            },
        },
        "status": {"enum": STATUSES},
        "totalAmount": {"type": "number", "minimum": 0},
        "currency": {"const": "EUR"},
        "deliveryZone": {"enum": ["CENTER", "OUTSKIRTS"]},
        "cancellationReason": {"type": ["string", "null"]},
    },
}

SUMMARY_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["id", "status", "totalAmount", "currency", "deliveryZone"],
        "properties": {key: ORDER_SCHEMA["properties"][key] for key in ["id", "status", "totalAmount", "currency", "deliveryZone"]},
    },
}

ERROR_SCHEMA = {
    "type": "object",
    "required": ["timestamp", "status", "error", "message", "path"],
    "properties": {
        "timestamp": {"type": "string", "format": "date-time"},
        "status": {"type": "integer"},
        **{key: {"type": "string", "minLength": 1} for key in ["error", "message", "path"]},
    },
}
