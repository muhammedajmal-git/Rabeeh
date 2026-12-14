"""Root URL routing and PostgreSQL health check for Stockora backend."""
from django.conf import settings
from django.db import DatabaseError, OperationalError, connection
from django.urls import include, path
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def check_postgresql_health():
    """Verify PostgreSQL connectivity safely without exposing database credentials."""
    db_cfg = settings.DATABASES.get('default', {})
    password = db_cfg.get('PASSWORD', '')
    if password == 'YOUR_POSTGRES_PASSWORD':
        return (
            False,
            'PostgreSQL password is still using a placeholder. Update DB_PASSWORD in .env to connect.',
        )
    try:
        connection.ensure_connection()
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        return True, 'Connected to PostgreSQL database.'
    except (OperationalError, DatabaseError):
        return (
            False,
            'Unable to connect to PostgreSQL. Verify PostgreSQL service, database existence, and .env credentials.',
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def health_view(request):
    """Health check endpoint verifying PostgreSQL database readiness."""
    connected, message = check_postgresql_health()
    return Response(
        {
            'success': True,
            'data': {
                'service': 'Rabeeh API',
                'status': 'ok' if connected else 'degraded',
                'database': 'connected' if connected else 'disconnected',
                'engine': 'postgresql',
                'message': message,
            },
        },
        status=status.HTTP_200_OK if connected else status.HTTP_503_SERVICE_UNAVAILABLE,
    )


urlpatterns = [
    path('api/v1/health/', health_view, name='health-check'),
    path('api/v1/auth/', include('accounts.urls')),
    path('api/v1/categories/', include('categories.urls')),
    path('api/v1/masters/', include('masters.urls')),
    path('api/v1/products/', include('products.urls')),
    path('api/v1/inventory/', include('inventory.urls')),
    path('api/v1/billing/', include('billing.urls')),
    path('api/v1/reports/', include('reports.urls')),
    path('api/v1/settings/', include('settings_app.urls')),
]
