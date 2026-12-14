"""API views for Product Management."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from config.pagination import pagination_meta, parse_pagination
from config.responses import api_success
from products import services
from products.serializers import ProductCreateSerializer, ProductUpdateSerializer


class ProductListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page, limit, skip = parse_pagination(request, default_limit=20, max_limit=500)
        total, items = services.list_products(
            search=request.query_params.get('search', ''),
            category_id=request.query_params.get('category_id', ''),
            brand_id=request.query_params.get('brand_id', ''),
            status_filter=request.query_params.get('status', ''),
            stock_state=request.query_params.get('stock_state', ''),
            sort_by=request.query_params.get('sort_by', 'created_at'),
            sort_dir=request.query_params.get('sort_dir', 'desc'),
            skip=skip,
            limit=limit,
        )
        return api_success(data=items, meta=pagination_meta(total, page, limit))

    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        created = services.create_product(serializer.validated_data, user_id=request.user.id)
        return api_success(
            data=created,
            message='Product created successfully.',
            status_code=status.HTTP_201_CREATED,
        )


class ProductDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, product_id):
        return api_success(data=services.get_product(product_id))

    def put(self, request, product_id):
        serializer = ProductUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_product(product_id, serializer.validated_data, user_id=request.user.id)
        return api_success(data=updated, message='Product updated successfully.')

    def patch(self, request, product_id):
        serializer = ProductUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_product(product_id, serializer.validated_data, user_id=request.user.id)
        return api_success(data=updated, message='Product updated successfully.')

    def delete(self, request, product_id):
        result = services.delete_or_archive_product(product_id)
        return api_success(data=result, message=result['message'])
