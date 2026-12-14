"""API views for Category Master."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from categories import services
from categories.serializers import CategoryCreateUpdateSerializer, CategoryPatchSerializer
from config.responses import api_success


class CategoryListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        search = request.query_params.get('search', '')
        active_only = request.query_params.get('active_only', '').lower() in ('1', 'true', 'yes')
        data = services.list_categories(search=search, active_only=active_only)
        return api_success(data=data)

    def post(self, request):
        serializer = CategoryCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        created = services.create_category(serializer.validated_data)
        return api_success(
            data=created,
            message='Category created successfully.',
            status_code=status.HTTP_201_CREATED,
        )


class CategoryDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, category_id):
        return api_success(data=services.get_category(category_id))

    def put(self, request, category_id):
        serializer = CategoryCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_category(category_id, serializer.validated_data)
        return api_success(data=updated, message='Category updated successfully.')

    def patch(self, request, category_id):
        serializer = CategoryPatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_category(category_id, serializer.validated_data)
        return api_success(data=updated, message='Category updated successfully.')

    def delete(self, request, category_id):
        result = services.delete_category(category_id)
        return api_success(data=result, message='Category deleted successfully.')
