"""API views for Inventory movements and adjustments."""
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from config.pagination import pagination_meta, parse_pagination
from config.responses import api_success
from inventory import services
from inventory.serializers import StockAdjustmentSerializer


class StockMovementListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page, limit, skip = parse_pagination(request, default_limit=25, max_limit=200)
        total, items = services.list_movements(
            product_id=request.query_params.get('product_id', ''),
            movement_type=request.query_params.get('movement_type', ''),
            search=request.query_params.get('search', ''),
            start_date=request.query_params.get('start_date'),
            end_date=request.query_params.get('end_date'),
            skip=skip,
            limit=limit,
        )
        return api_success(data=items, meta=pagination_meta(total, page, limit))


class StockAdjustView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = StockAdjustmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = services.adjust_stock_manual(
            product_id=serializer.validated_data['product_id'],
            adjustment_type=serializer.validated_data['adjustment_type'],
            quantity=serializer.validated_data['quantity'],
            note=serializer.validated_data.get('note', ''),
            user_id=request.user.id,
        )
        return api_success(data=result, message='Stock adjusted successfully.')
