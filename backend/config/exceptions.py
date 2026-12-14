"""Custom exceptions and DRF exception handler for Stockora."""
import logging
from django.db import DatabaseError, IntegrityError, OperationalError
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response

logger = logging.getLogger(__name__)


class StockoraAPIError(Exception):
    """Base application exception mapped to structured JSON API responses."""

    status_code = status.HTTP_400_BAD_REQUEST
    code = 'BAD_REQUEST'
    default_message = 'An error occurred while processing your request.'

    def __init__(self, message=None, code=None, status_code=None, details=None):
        self.message = message or self.default_message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        self.details = details
        super().__init__(self.message)


class ValidationError(StockoraAPIError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = 'VALIDATION_ERROR'
    default_message = 'Invalid input data.'


class AuthenticationError(StockoraAPIError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = 'AUTHENTICATION_FAILED'
    default_message = 'Authentication credentials are invalid or expired.'


class PermissionDeniedError(StockoraAPIError):
    status_code = status.HTTP_403_FORBIDDEN
    code = 'PERMISSION_DENIED'
    default_message = 'You do not have permission to perform this action.'


class NotFoundError(StockoraAPIError):
    status_code = status.HTTP_404_NOT_FOUND
    code = 'NOT_FOUND'
    default_message = 'The requested resource was not found.'


class ConflictError(StockoraAPIError):
    status_code = status.HTTP_409_CONFLICT
    code = 'CONFLICT'
    default_message = 'Operation conflicts with existing data.'


class DatabaseNotConfiguredError(StockoraAPIError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    code = 'DATABASE_NOT_CONFIGURED'
    default_message = (
        'PostgreSQL connection is not configured yet. '
        'Please update DB_PASSWORD and database settings in .env.'
    )


class DatabaseUnavailableError(StockoraAPIError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    code = 'DATABASE_UNAVAILABLE'
    default_message = (
        'Unable to connect to the PostgreSQL database. '
        'Verify your PostgreSQL service, database name, credentials, and migrations.'
    )


def _extract_drf_message(data):
    if isinstance(data, dict):
        if 'detail' in data:
            return str(data['detail'])
        first_key = next(iter(data), None)
        if first_key:
            val = data[first_key]
            if isinstance(val, list) and val:
                return f'{first_key}: {val[0]}'
            return f'{first_key}: {val}'
    if isinstance(data, list) and data:
        return str(data[0])
    return 'Request failed.'


def custom_exception_handler(exc, context):
    """Return consistent JSON error structures without leaking sensitive config."""
    if isinstance(exc, StockoraAPIError):
        return Response(
            {
                'success': False,
                'error': {
                    'code': exc.code,
                    'message': exc.message,
                    'details': exc.details,
                },
            },
            status=exc.status_code,
        )

    if isinstance(exc, IntegrityError):
        logger.warning('Database integrity constraint error: %s', exc.__class__.__name__)
        return Response(
            {
                'success': False,
                'error': {
                    'code': 'CONFLICT',
                    'message': 'This operation conflicts with existing records or uniqueness rules.',
                    'details': None,
                },
            },
            status=status.HTTP_409_CONFLICT,
        )

    if isinstance(exc, (OperationalError, DatabaseError)):
        logger.error('PostgreSQL database error: %s', exc.__class__.__name__)
        return Response(
            {
                'success': False,
                'error': {
                    'code': 'DATABASE_ERROR',
                    'message': (
                        'PostgreSQL database error occurred. '
                        'Ensure PostgreSQL is running, credentials in .env are valid, and migrations are applied.'
                    ),
                    'details': None,
                },
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    from rest_framework.views import exception_handler

    response = exception_handler(exc, context)
    if response is not None:
        code = getattr(exc, 'default_code', 'API_ERROR')
        if isinstance(exc, APIException):
            code = str(getattr(exc, 'default_code', 'API_ERROR')).upper()
        message = _extract_drf_message(response.data)
        return Response(
            {
                'success': False,
                'error': {
                    'code': code,
                    'message': message,
                    'details': response.data if isinstance(response.data, dict) else None,
                },
            },
            status=response.status_code,
        )

    logger.exception('Unhandled server exception')
    return Response(
        {
            'success': False,
            'error': {
                'code': 'INTERNAL_SERVER_ERROR',
                'message': 'An unexpected server error occurred.',
                'details': None,
            },
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
