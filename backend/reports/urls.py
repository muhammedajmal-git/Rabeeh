"""URL patterns for reports and dashboard."""
from django.urls import path
from reports.views import DashboardView, ReportExportView, ReportGenerateView

urlpatterns = [
    path('dashboard/', DashboardView.as_view(), name='dashboard-summary'),
    path('generate/', ReportGenerateView.as_view(), name='report-generate'),
    path('export/', ReportExportView.as_view(), name='report-export'),
]
