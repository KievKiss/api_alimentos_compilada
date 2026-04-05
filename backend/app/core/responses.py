from typing import Any


def success_response(data: Any = None, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    return {'success': True, 'data': data, 'meta': meta, 'error': None}


def error_response(message: str, code: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    return {'success': False, 'data': None, 'meta': None, 'error': {'code': code, 'message': message, 'details': details or {}}}
