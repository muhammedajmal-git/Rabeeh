"""Standardized JSON response helpers."""
from rest_framework import status
from rest_framework.response import Response


def api_success(data=None, message=None, meta=None, status_code=status.HTTP_200_OK):
    """Build consistent success envelope."""
    payload = {'success': True}
    if message is not None:
        payload['message'] = message
    payload['data'] = data
    if meta is not None:
        payload['meta'] = meta
    return Response(payload, status=status_code)
