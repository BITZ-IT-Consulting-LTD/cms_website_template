from datetime import datetime

from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from rest_framework.views import APIView
from rest_framework.response import Response
from reports.models import Report
from reports.notifications import (
    notify_new_report, notify_possible_help_request, run_after_commit,
)
from .models import FeedbackMessage
from .serializers import (
    FeedbackCreateSerializer, FeedbackMessageSerializer, FeedbackToReportSerializer,
)
from .exports import generate_feedback_pdf, write_feedback_csv


class HasManageFeedback(permissions.BasePermission):
    """
    Viewing/managing submitted feedback previously required nothing more
    than IsAuthenticated -- any logged-in account, including a bare Viewer,
    could read and moderate feedback. Now requires the 'manage_feedback'
    permission (see users/models.py's Role/Permission system), seeded onto
    Editor/Admin by default. The public submission endpoint
    (FeedbackCreateView) is unaffected -- it stays AllowAny.
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.has_permission('manage_feedback')


def _parse_export_date(value):
    """Parse an optional 'YYYY-MM-DD' query param into a date, or None.

    Returns None both when `value` is falsy (param omitted) and when it
    fails to parse; callers distinguish those cases by checking `value`
    itself.
    """
    if not value:
        return None
    try:
        return datetime.strptime(value, '%Y-%m-%d').date()
    except ValueError:
        return None

class FeedbackCreateView(generics.CreateAPIView):
    """
    POST /api/contact/feedback/ - Submit general feedback/inquiry
    Public endpoint.
    """
    queryset = FeedbackMessage.objects.all()
    # Use the restricted serializer so anonymous submitters can't set
    # is_processed/is_archived on their own message.
    serializer_class = FeedbackCreateSerializer
    permission_classes = [permissions.AllowAny]

    def perform_create(self, serializer):
        message = serializer.save()
        if message.needs_urgent_attention:
            run_after_commit(notify_possible_help_request, message.pk)

class FeedbackListView(generics.ListAPIView):
    """
    GET /api/contact/feedback/list/ - List general feedback/inquiries
    Admin only.
    """
    queryset = (
        FeedbackMessage.objects
        .select_related('reviewed_by', 'report')
        .order_by('-submitted_at')
    )
    serializer_class = FeedbackMessageSerializer
    permission_classes = [HasManageFeedback]
    # FeedbackAdmin.vue fetches once and does its own status filtering/
    # tabs/downloads client-side -- same issue as ReportListView: the global
    # PageNumberPagination (PAGE_SIZE=20) was silently truncating this to
    # the 20 most recent messages, so anything older was invisible to every
    # tab/filter.
    pagination_class = None

class FeedbackDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET/PATCH/DELETE /api/contact/feedback/<id>/ - Manage individual feedback
    Admin only.
    """
    queryset = FeedbackMessage.objects.all()
    serializer_class = FeedbackMessageSerializer
    permission_classes = [HasManageFeedback]

    def perform_update(self, serializer):
        from django.utils import timezone

        instance = serializer.instance
        was_processed = instance.is_processed
        obj = serializer.save()

        # Stamp who reviewed it (and when) as it transitions to processed;
        # clear the stamp if it's moved back to unreviewed.
        if obj.is_processed and not was_processed:
            obj.reviewed_by = self.request.user
            obj.reviewed_at = timezone.now()
            obj.save(update_fields=['reviewed_by', 'reviewed_at'])
        elif not obj.is_processed and was_processed:
            obj.reviewed_by = None
            obj.reviewed_at = None
            obj.save(update_fields=['reviewed_by', 'reviewed_at'])


class FeedbackConvertView(APIView):
    """
    POST /api/contact/feedback/<id>/convert/ - turn a message into a case.

    Creates a Report from the message, links the two and marks the message
    reviewed. Needs both permissions: the caller reads feedback and creates a
    case that then appears in Reports & Cases.
    """
    permission_classes = [HasManageFeedback]

    def post(self, request, pk):
        if not request.user.has_permission('manage_reports'):
            raise PermissionDenied('You need permission to manage reports to create a case.')

        serializer = FeedbackToReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            # Locked so two people clicking at once can't create two cases.
            message = get_object_or_404(FeedbackMessage.objects.select_for_update(), pk=pk)
            if message.report_id:
                return Response(
                    {'detail': f'A case already exists for this message: {message.report.reference_number}.'},
                    status=409,
                )

            staff_name = request.user.get_full_name() or request.user.username
            received = timezone.localtime(message.submitted_at).strftime('%d %b %Y, %H:%M')
            notes = f'Created by {staff_name} from General Feedback message #{message.pk}, received {received}.'
            if data['notes'].strip():
                notes += f"\n\n{data['notes'].strip()}"

            name = (message.name or '').strip()
            report = Report.objects.create(
                category=data['category'],
                reporting_for=data['reporting_for'],
                description=message.message,
                contact_name=name[:200],
                contact_email=message.email or '',
                contact_phone=data['contact_phone'],
                location=data['location'],
                is_anonymous=not name,
                notes=notes,
            )
            message.report = report
            message.is_archived = False
            if not message.is_processed:
                message.is_processed = True
                message.reviewed_by = request.user
                message.reviewed_at = timezone.now()
            message.save()
            run_after_commit(notify_new_report, report)

        return Response(FeedbackMessageSerializer(message).data, status=201)


class FeedbackExportPDFView(APIView):
    """
    GET /api/contact/feedback/<id>/export/pdf/ - Single-message PDF download.
    Admin only.
    """
    permission_classes = [HasManageFeedback]

    def get(self, request, pk):
        try:
            message = FeedbackMessage.objects.get(pk=pk)
        except FeedbackMessage.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=404)

        buffer = generate_feedback_pdf(message)
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = (
            f'attachment; filename="feedback-{message.id}.pdf"'
        )
        return response


class FeedbackExportCSVView(APIView):
    """
    GET /api/contact/feedback/export/csv/?status=pending|reviewed|archived|all
        &date_from=YYYY-MM-DD&date_to=YYYY-MM-DD
    Bulk CSV download, scoped to the active status filter and an optional
    submitted_at date range. Both date params are optional and inclusive;
    omitting one leaves that end of the range open. Admin only.
    """
    permission_classes = [HasManageFeedback]

    def get(self, request):
        status_filter = (request.query_params.get('status') or 'all').lower()
        queryset = FeedbackMessage.objects.all().order_by('-submitted_at')

        if status_filter == 'pending':
            queryset = queryset.filter(is_processed=False, is_archived=False)
        elif status_filter == 'reviewed':
            queryset = queryset.filter(is_processed=True, is_archived=False)
        elif status_filter == 'archived':
            queryset = queryset.filter(is_archived=True)
        # 'all' (or anything unrecognised) leaves the queryset unfiltered.

        date_from_str = request.query_params.get('date_from')
        date_to_str = request.query_params.get('date_to')
        date_from = _parse_export_date(date_from_str)
        date_to = _parse_export_date(date_to_str)

        if date_from_str and date_from is None:
            return Response(
                {'detail': 'Invalid date_from, expected YYYY-MM-DD.'}, status=400
            )
        if date_to_str and date_to is None:
            return Response(
                {'detail': 'Invalid date_to, expected YYYY-MM-DD.'}, status=400
            )

        # Compare on the calendar date of submitted_at (not a naive string
        # comparison against the datetime) so date_to's whole day is
        # included rather than being cut off at midnight.
        if date_from:
            queryset = queryset.filter(submitted_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(submitted_at__date__lte=date_to)

        if date_from or date_to:
            range_from = date_from_str or 'start'
            range_to = date_to_str or 'present'
            filename = f"general-feedback-{status_filter}-{range_from}_to_{range_to}.csv"
        else:
            date_str = timezone.localtime(timezone.now()).strftime('%Y-%m-%d')
            filename = f"general-feedback-{status_filter}-{date_str}.csv"

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return write_feedback_csv(response, queryset)
