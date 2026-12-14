"""API views for Dashboard analytics, Reports, and PDF/Excel exports."""
from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from config.exceptions import ValidationError
from config.responses import api_success
from reports import exporters, services


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = services.get_dashboard_data(
            preset=request.query_params.get('preset', 'month'),
            start_date=request.query_params.get('start_date'),
            end_date=request.query_params.get('end_date'),
        )
        return api_success(data=data)


class ReportGenerateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = services.generate_report(
            report_type=request.query_params.get('type', 'product_list'),
            start_date=request.query_params.get('start_date'),
            end_date=request.query_params.get('end_date'),
            category_id=request.query_params.get('category_id', ''),
            product_id=request.query_params.get('product_id', ''),
            invoice_number=request.query_params.get('invoice_number', ''),
        )
        return api_success(data=data)


class ReportExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        export_fmt = request.query_params.get('export_format', request.query_params.get('format', 'pdf')).lower()
        report_type = request.query_params.get('type', 'product_list')
        report_data = services.generate_report(
            report_type=report_type,
            start_date=request.query_params.get('start_date'),
            end_date=request.query_params.get('end_date'),
            category_id=request.query_params.get('category_id', ''),
            product_id=request.query_params.get('product_id', ''),
            invoice_number=request.query_params.get('invoice_number', ''),
        )

        if export_fmt in ('xlsx', 'excel'):
            content = exporters.export_report_excel(report_data)
            response = HttpResponse(
                content,
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            )
            response['Content-Disposition'] = f'attachment; filename="rabeeh_{report_type}.xlsx"'
            return response

        if export_fmt == 'pdf':
            content = exporters.export_report_pdf(report_data)
            response = HttpResponse(content, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="rabeeh_{report_type}.pdf"'
            return response

        raise ValidationError('Unsupported export format. Use pdf or xlsx.')
