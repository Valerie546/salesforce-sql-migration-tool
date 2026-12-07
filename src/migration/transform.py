"""Value conversion between Salesforce and SQL."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from src.utils.helpers import json_safe

_TRANSFORMS = {
    "trim": lambda v: v.strip() if isinstance(v, str) else v,
    "upper": lambda v: v.upper() if isinstance(v, str) else v,
    "lower": lambda v: v.lower() if isinstance(v, str) else v,
    "none_if_blank": lambda v: None if isinstance(v, str) and not v.strip() else v,
}


def apply_transform(name, value):
    if not name:
        return value
    if name not in _TRANSFORMS:
        raise ValueError(f"Unknown transform: {name}")
    return _TRANSFORMS[name](value)


def to_sql_value(value: Any, sf_type: str = "string"):
    """Salesforce JSON value -> value a SQL driver accepts."""
    if value is None:
        return None
    if sf_type == "boolean":
        return bool(value)
    if sf_type in ("int", "long"):
        return int(value)
    if sf_type in ("double", "currency", "percent"):
        return float(value)
    if isinstance(value, (dict, list)):
        return str(value)
    return value


def to_sf_value(value: Any, sf_type: str = "string"):
    """SQL value -> JSON-safe value for Salesforce."""
    if value is None:
        return None
    if isinstance(value, str) and sf_type not in ("string", "textarea", "picklist", "id", "reference", "email", "phone", "url"):
        if value.strip() == "":
            return None
    if sf_type == "boolean":
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "y", "t")
        return bool(value)
    if sf_type in ("int", "long"):
        return int(float(value))
    if sf_type in ("double", "currency", "percent"):
        return float(value) if not isinstance(value, Decimal) else float(value)
    if sf_type == "date" and isinstance(value, datetime):
        return value.date().isoformat()
    if sf_type == "date" and isinstance(value, str):
        return value[:10]
    return json_safe(value)
