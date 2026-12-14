"""API views for Units, Brands, and Payment Modes."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from config.responses import api_success
from masters import services
from masters.serializers import (
    SimpleMasterPatchSerializer,
    SimpleMasterSerializer,
    UnitPatchSerializer,
    UnitSerializer,
)


def _bool_param(request, key):
    return request.query_params.get(key, '').lower() in ('1', 'true', 'yes')


class UnitListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = services.list_units(
            search=request.query_params.get('search', ''),
            active_only=_bool_param(request, 'active_only'),
        )
        return api_success(data=data)

    def post(self, request):
        serializer = UnitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        created = services.create_unit(serializer.validated_data)
        return api_success(data=created, message='Unit created successfully.', status_code=status.HTTP_201_CREATED)


class UnitDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, unit_id):
        return api_success(data=services.get_unit(unit_id))

    def put(self, request, unit_id):
        serializer = UnitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_unit(unit_id, serializer.validated_data)
        return api_success(data=updated, message='Unit updated successfully.')

    def patch(self, request, unit_id):
        serializer = UnitPatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_unit(unit_id, serializer.validated_data)
        return api_success(data=updated, message='Unit updated successfully.')

    def delete(self, request, unit_id):
        return api_success(data=services.delete_unit(unit_id), message='Unit deleted successfully.')


class BrandListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = services.list_simple_master(
            'brands',
            search=request.query_params.get('search', ''),
            active_only=_bool_param(request, 'active_only'),
            product_ref_field='brand_id',
        )
        return api_success(data=data)

    def post(self, request):
        serializer = SimpleMasterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        created = services.create_simple_master('brands', 'Brand', serializer.validated_data)
        return api_success(data=created, message='Brand created successfully.', status_code=status.HTTP_201_CREATED)


class BrandDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, brand_id):
        serializer = SimpleMasterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_simple_master(
            'brands', 'Brand', brand_id, serializer.validated_data, sync_product_field=('brand_id', 'brand_name')
        )
        return api_success(data=updated, message='Brand updated successfully.')

    def patch(self, request, brand_id):
        serializer = SimpleMasterPatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_simple_master(
            'brands', 'Brand', brand_id, serializer.validated_data, sync_product_field=('brand_id', 'brand_name')
        )
        return api_success(data=updated, message='Brand updated successfully.')

    def delete(self, request, brand_id):
        result = services.delete_simple_master('brands', 'Brand', brand_id, 'products', 'brand_id')
        return api_success(data=result, message='Brand deleted successfully.')


class PaymentModeListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = services.list_simple_master(
            'payment_modes',
            search=request.query_params.get('search', ''),
            active_only=_bool_param(request, 'active_only'),
        )
        return api_success(data=data)

    def post(self, request):
        serializer = SimpleMasterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        created = services.create_simple_master('payment_modes', 'Payment mode', serializer.validated_data)
        return api_success(
            data=created, message='Payment mode created successfully.', status_code=status.HTTP_201_CREATED
        )


class PaymentModeDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, mode_id):
        serializer = SimpleMasterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_simple_master('payment_modes', 'Payment mode', mode_id, serializer.validated_data)
        return api_success(data=updated, message='Payment mode updated successfully.')

    def patch(self, request, mode_id):
        serializer = SimpleMasterPatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_simple_master('payment_modes', 'Payment mode', mode_id, serializer.validated_data)
        return api_success(data=updated, message='Payment mode updated successfully.')

    def delete(self, request, mode_id):
        result = services.delete_simple_master(
            'payment_modes', 'Payment mode', mode_id, 'invoices', 'payment_mode_id'
        )
        return api_success(data=result, message='Payment mode deleted successfully.')
