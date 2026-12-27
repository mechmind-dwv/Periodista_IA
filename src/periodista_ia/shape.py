"""Describe the structure of API responses without exposing their values.

Used to verify a source *before* writing its collector: we learn which fields
exist and of what type, but never print or store personal data by accident.
"""

from __future__ import annotations

from typing import Any


def shape(value: Any, depth: int = 4) -> Any:
    """Return the structure of `value` (field names and type names, never values)."""
    if isinstance(value, dict):
        if depth <= 0:
            return f"dict[{len(value)}]"
        return {key: shape(item, depth - 1) for key, item in value.items()}
    if isinstance(value, list):
        if not value:
            return "list[0]"
        if depth <= 0:
            return f"list[{len(value)}]"
        return {f"list[{len(value)}]": shape(value[0], depth - 1)}
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    return type(value).__name__


def summarize_openapi(spec: Any) -> list[str]:
    """One line per operation: `METHOD /path (param, param, ...)`."""
    if not isinstance(spec, dict) or not isinstance(spec.get("paths"), dict):
        return []
    http_methods = {"get", "post", "put", "patch", "delete", "head", "options"}
    lines: list[str] = []
    for path, operations in spec["paths"].items():
        if not isinstance(operations, dict):
            continue
        for method, operation in operations.items():
            if method.lower() not in http_methods or not isinstance(operation, dict):
                continue
            names = []
            for param in operation.get("parameters") or []:
                if isinstance(param, dict):
                    names.append(str(param.get("name") or param.get("$ref") or "?"))
            lines.append(f"{method.upper()} {path} ({', '.join(names)})")
    return sorted(lines)
