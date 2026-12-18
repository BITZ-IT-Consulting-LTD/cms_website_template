from django.urls import path
from .views import (
    ReportCreateView, ReportListView, ReportDetailView, ReportFollowUpCreateView,
    PublicReportStatsView, NormalizedCallStatsView,
    ReportExportPDFView, ReportExportCSVView, ReportAssigneeListView,
    HelplineCaseView
)
from cms.views import HistoryAPIView
from .models import Report

app_name = 'reports'

urlpatterns = [
    path('', ReportCreateView.as_view(), name='report-create'),
    path('list/', ReportListView.as_view(), name='report-list'),
    path('assignees/', ReportAssigneeListView.as_view(), name='report-assignees'),
    path('export/csv/', ReportExportCSVView.as_view(), name='report-export-csv'),
    path('<int:pk>/export/pdf/', ReportExportPDFView.as_view(), name='report-export-pdf'),
    path('<int:pk>/', ReportDetailView.as_view(), name='report-detail'),
    path('<int:pk>/helpline-case/', HelplineCaseView.as_view(), name='report-helpline-case'),
    path('<int:pk>/history/', HistoryAPIView.as_view(model=Report), name='report-history'),
    path('<int:report_id>/followup/', ReportFollowUpCreateView.as_view(), name='followup-create'),
    path('stats/public/', PublicReportStatsView.as_view(), name='report-stats-public'),
    path('stats/keypair/', NormalizedCallStatsView.as_view(), name='report-stats-keypair'),
]
