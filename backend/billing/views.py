"""API views for Billing and Invoices."""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from billing import services
from billing.serializers import CancelInvoiceSerializer, InvoiceCreateUpdateSerializer
from config.pagination import pagination_meta, parse_pagination
from config.responses import api_success


class InvoiceListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page, limit, skip = parse_pagination(request, default_limit=20, max_limit=200)
        total, items = services.list_invoices(
            search=request.query_params.get('search', ''),
            status_filter=request.query_params.get('status', ''),
            payment_status=request.query_params.get('payment_status', ''),
            preset=request.query_params.get('preset', 'all'),
            start_date=request.query_params.get('start_date'),
            end_date=request.query_params.get('end_date'),
            skip=skip,
            limit=limit,
        )
        return api_success(data=items, meta=pagination_meta(total, page, limit))

    def post(self, request):
        serializer = InvoiceCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        created = services.create_invoice(serializer.validated_data, user_id=request.user.id)
        return api_success(
            data=created,
            message=f'Invoice {created["invoice_number"]} created successfully.',
            status_code=status.HTTP_201_CREATED,
        )


class InvoiceDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, invoice_id):
        return api_success(data=services.get_invoice(invoice_id))

    def put(self, request, invoice_id):
        serializer = InvoiceCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_invoice(invoice_id, serializer.validated_data, user_id=request.user.id)
        return api_success(
            data=updated,
            message=f'Invoice {updated["invoice_number"]} updated successfully.',
        )

    def patch(self, request, invoice_id):
        serializer = InvoiceCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.update_invoice(invoice_id, serializer.validated_data, user_id=request.user.id)
        return api_success(
            data=updated,
            message=f'Invoice {updated["invoice_number"]} updated successfully.',
        )


class InvoiceCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, invoice_id):
        serializer = CancelInvoiceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cancelled = services.cancel_invoice(
            invoice_id,
            reason=serializer.validated_data.get('reason', ''),
            user_id=request.user.id,
        )
        return api_success(
            data=cancelled,
            message=f'Invoice {cancelled["invoice_number"]} cancelled and stock restored.',
        )


class InvoiceReprintView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, invoice_id):
        updated = services.mark_invoice_printed(invoice_id)
        return api_success(data=updated, message='Print count updated.')
