from datetime import datetime

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status, serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.db import DatabaseError, transaction
from . import openchs, openchs_cases
from .models import Report, ReportFollowUp
from .serializers import (
    ReportCreateSerializer, ReportListSerializer, ReportDetailSerializer,
    ReportUpdateSerializer, ReportFollowUpCreateSerializer, HelplineCaseSerializer
)
from .exports import generate_report_pdf, write_reports_csv
from .notifications import (
    notify_escalated, notify_new_report, run_after_commit, users_with_permission,
)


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


def _parse_export_int(value):
    """Parse an optional integer query param, or None.

    Returns None both when `value` is falsy (param omitted) and when it
    fails to parse; callers distinguish those cases by checking `value`
    itself.
    """
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


class AllowAnyPost(permissions.BasePermission):
    """Allow anonymous POST, but require auth for other methods"""
    
    def has_permission(self, request, view):
        if request.method == 'POST':
            return True
        return request.user.is_authenticated and request.user.has_permission('manage_reports')


import logging

# Get an instance of a logger
logger = logging.getLogger(__name__)

class ReportCreateView(generics.CreateAPIView):
    """
    POST /api/reports/ - Submit a report (anonymous allowed, no auth required)
    """
    queryset = Report.objects.all()
    serializer_class = ReportCreateSerializer
    permission_classes = [permissions.AllowAny]
    
    # Support file uploads
    # Support file uploads and JSON
    from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def perform_create(self, serializer):
        # Capture IP address and user agent for security
        request = self.request
        ip_address = self.get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        

        to_helpline = openchs.is_configured()
        report = serializer.save(
            ip_address=ip_address,
            user_agent=user_agent,
            helpline_status=Report.HelplineStatus.PENDING if to_helpline else '',
        )
        
        # Best-effort and off the request path: submitting a report never blocks
        # on (or fails because of) a slow or unavailable mail server.
        run_after_commit(notify_new_report, report)
        if to_helpline:
            run_after_commit(openchs.send_report, report.pk)

    def get_client_ip(self, request):
        """Get client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def create(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                serializer = self.get_serializer(data=request.data)
                if not serializer.is_valid():
                     logger.error(f"Validation Errors: {serializer.errors}")
                     return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                
                self.perform_create(serializer)
                
                # Database committed due to transaction block success
                
                # Return only reference number as per strict contract
                return Response({
                    'reference_number': serializer.instance.reference_number
                }, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error creating report: {e}", exc_info=True)
            # Re-raise validation errors or handle gracefully
            if isinstance(e, (serializers.ValidationError, PermissionDenied)):
                 raise e
            return Response({"detail": "An unexpected error occurred."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ReportListView(generics.ListAPIView):
    """
    GET /api/reports/ - List all reports (Editors/Admins only)
    """
    queryset = Report.objects.select_related('assigned_to')
    serializer_class = ReportListSerializer
    permission_classes = [permissions.IsAuthenticated]
    # The admin Reports table fetches once and does its own search/filter/
    # sort/pagination entirely client-side (ReportsView.vue). The global
    # PageNumberPagination (PAGE_SIZE=20) was silently truncating that fetch
    # to the 20 most recent reports, so every filter -- status, category,
    # reporting-for, age range -- only ever searched within that page and
    # silently missed anything older, making filters that should have
    # matches (e.g. "Adult (Other)") appear broken/empty.
    pagination_class = None

    def get_queryset(self):
        if not self.request.user.has_permission('manage_reports'):
            raise PermissionDenied("Only Editors and Admins can view reports.")
        
        queryset = super().get_queryset()
        
        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by category
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        
        # Filter by assigned user
        assigned_to_me = self.request.query_params.get('assigned_to_me')
        if assigned_to_me:
            queryset = queryset.filter(assigned_to=self.request.user)
        
        return queryset


class ReportDetailView(generics.RetrieveUpdateAPIView):
    """
    GET /api/reports/<id>/ - Get report detail (Editors/Admins only)
    PUT/PATCH /api/reports/<id>/ - Update report status (Editors/Admins only)
    """
    queryset = Report.objects.select_related('assigned_to')
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if not self.request.user.has_permission('manage_reports'):
            raise PermissionDenied("Only Editors and Admins can view reports.")
        return super().get_queryset()
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return ReportUpdateSerializer
        return ReportDetailSerializer

    def perform_update(self, serializer):
        old_status = serializer.instance.status
        status_note = serializer.validated_data.pop('status_note', '').strip()
        user = self.request.user

        new_status = serializer.validated_data.get('status', old_status)
        stamps = {}
        if new_status != old_status:
            now = timezone.now()
            if new_status == Report.Status.ESCALATED:
                stamps['escalated_at'] = now
            elif new_status == Report.Status.FORWARDED:
                stamps['forwarded_to_openchs_at'] = now
            elif new_status == Report.Status.RESOLVED:
                stamps['resolved_at'] = now
            # Re-opening a case clears its resolved date; closing one keeps it.
            if new_status not in (Report.Status.RESOLVED, Report.Status.CLOSED):
                stamps['resolved_at'] = None

        with transaction.atomic():
            obj = serializer.save(**stamps)
            if status_note:
                ReportFollowUp.objects.create(
                    report=obj, action_taken=status_note, created_by=user
                )

            if new_status == old_status:
                return

            logger.info(
                f"Report {obj.reference_number} moved from {old_status} to {new_status} by {user.username}"
            )
            if new_status == Report.Status.ESCALATED:
                run_after_commit(notify_escalated, obj, user.get_full_name() or user.username)
            elif new_status == Report.Status.FORWARDED:
                # Best-effort: never blocks or breaks the status update.
                # Reports already on the helpline are not sent a second time.
                if openchs.is_configured():
                    openchs.queue_report(obj.pk)
                    run_after_commit(openchs.send_report, obj.pk)


class HelplineCaseView(APIView):
    """
    GET  /api/reports/<id>/helpline-case/ - the helpline's choices for the form.
    POST /api/reports/<id>/helpline-case/ - open a case on the helpline.
    """
    permission_classes = [permissions.IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not request.user.has_permission('manage_reports'):
            raise PermissionDenied("Only Editors and Admins can create cases.")

    @staticmethod
    def problem(message, code=status.HTTP_502_BAD_GATEWAY):
        return Response({'detail': message}, status=code)

    def get(self, request, pk):
        report = get_object_or_404(Report, pk=pk)
        if not openchs.is_configured():
            return self.problem('The CMS is not connected to the helpline.', 409)
        try:
            return Response(openchs_cases.form_options(report))
        except openchs.HelplineError as e:
            return self.problem(str(e))

    def post(self, request, pk):
        report = get_object_or_404(Report, pk=pk)
        if not openchs.is_configured():
            return self.problem('The CMS is not connected to the helpline.', 409)
        form = HelplineCaseSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        choices = form.validated_data
        try:
            category = openchs_cases.category_name(choices['category_id'])
            locations = openchs_cases.location_options(report)[0] if choices['location_id'] else []
        except openchs.HelplineError as e:
            return self.problem(str(e))
        if not category:
            raise serializers.ValidationError({'category_id': 'Choose one of the listed categories.'})
        if choices['location_id'] and choices['location_id'] not in {o['id'] for o in locations}:
            raise serializers.ValidationError({'location_id': 'Choose one of the listed locations.'})

        # The row stays locked while the helpline answers, so two people
        # pressing the button together cannot open two cases.
        with transaction.atomic():
            try:
                with transaction.atomic():
                    report = Report.objects.select_for_update(nowait=True).get(pk=pk)
            except DatabaseError:
                return self.problem('Someone is already creating this case. Refresh the page in a moment.', 409)
            if report.status == Report.Status.CLOSED:
                return self.problem('This report is closed. Change its status first.', 409)
            if report.openchs_case_id:
                return self.problem(f'This report already has helpline case {report.openchs_case_id}.', 409)

            found = {}
            try:
                case_id, is_new = openchs_cases.create_case(
                    report, on_case=lambda case_id: found.update(id=case_id), **choices
                )
            except Exception as e:
                # Returned, not raised, so nothing is left half-recorded here.
                # The next attempt finds the same case by our reference number.
                reason = str(e) if isinstance(e, openchs.HelplineError) else 'Something went wrong.'
                logger.error('Helpline case for %s not completed: %s', report.reference_number,
                             reason if isinstance(e, openchs.HelplineError) else type(e).__name__)
                if found:
                    reason = (f'Case {found["id"]} was created, but not everyone in the report was added to it. '
                              f'Press Create Case again to finish; it will not create a second case. {reason}')
                return self.problem(reason)

            report.openchs_case_id = case_id
            report.status = Report.Status.FORWARDED
            report.forwarded_to_openchs_at = timezone.now()
            report.resolved_at = None
            report.save()
            ReportFollowUp.objects.create(
                report=report, created_by=request.user,
                action_taken=(
                    f'Created helpline case {case_id} ({category}).' if is_new
                    else f'Linked to helpline case {case_id}, which was already open for this report.'
                ),
            )
        logger.info('Report %s is helpline case %s, by %s', report.reference_number, case_id, request.user.username)
        return Response({'case_id': case_id, 'created': is_new}, status=201 if is_new else 200)


class ReportAssigneeListView(APIView):
    """
    GET /api/reports/assignees/ - people a case can be assigned to, i.e. active
    users who can manage reports. Names only, and open to every case manager:
    the full users list needs the separate 'manage_users' permission.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not request.user.has_permission('manage_reports'):
            raise PermissionDenied("Only Editors and Admins can view reports.")
        users = users_with_permission('manage_reports')
        people = [{'id': u.id, 'name': u.get_full_name() or u.username} for u in users]
        return Response(sorted(people, key=lambda p: p['name'].lower()))


class ReportExportPDFView(APIView):
    """
    GET /api/reports/<id>/export/pdf/ - Single-report PDF download.
    Editors/Admins only. Never includes ip_address, user_agent or
    encrypted_description.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        if not request.user.has_permission('manage_reports'):
            raise PermissionDenied("Only Editors and Admins can export reports.")

        try:
            report = Report.objects.select_related('assigned_to').get(pk=pk)
        except Report.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=404)

        buffer = generate_report_pdf(report)
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = (
            f'attachment; filename="report-{report.reference_number}.pdf"'
        )
        return response


class ReportExportCSVView(APIView):
    """
    GET /api/reports/export/csv/?status=...&category=...&reporting_for=...
        &date_from=YYYY-MM-DD&date_to=YYYY-MM-DD&age_min=...&age_max=...
    Bulk CSV download of all reports. Editors/Admins only. Never includes
    ip_address, user_agent or encrypted_description. Optionally scoped with
    the same ?status=/?category=/?reporting_for= query params as the report
    list/admin table filters, plus an optional created_at date range and an
    optional reported_person_age range (all bounds inclusive; omitting
    either end of a range leaves that end open).
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not request.user.has_permission('manage_reports'):
            raise PermissionDenied("Only Editors and Admins can export reports.")

        queryset = Report.objects.select_related('assigned_to').all()

        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        category = request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)

        reporting_for = request.query_params.get('reporting_for')
        if reporting_for:
            queryset = queryset.filter(reporting_for=reporting_for)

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

        # Compare on the calendar date of created_at (not a naive string
        # comparison against the datetime) so date_to's whole day is
        # included rather than being cut off at midnight.
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)

        age_min_str = request.query_params.get('age_min')
        age_max_str = request.query_params.get('age_max')
        age_min = _parse_export_int(age_min_str)
        age_max = _parse_export_int(age_max_str)

        if age_min_str and age_min is None:
            return Response(
                {'detail': 'Invalid age_min, expected an integer.'}, status=400
            )
        if age_max_str and age_max is None:
            return Response(
                {'detail': 'Invalid age_max, expected an integer.'}, status=400
            )

        if age_min is not None:
            queryset = queryset.filter(reported_person_age__gte=age_min)
        if age_max is not None:
            queryset = queryset.filter(reported_person_age__lte=age_max)

        if date_from or date_to:
            range_from = date_from_str or 'start'
            range_to = date_to_str or 'present'
            filename = f"case-reports-{range_from}_to_{range_to}.csv"
        else:
            date_str = timezone.localtime(timezone.now()).strftime('%Y-%m-%d')
            filename = f"case-reports-{date_str}.csv"

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return write_reports_csv(response, queryset)


class ReportFollowUpCreateView(generics.CreateAPIView):
    """
    POST /api/reports/<report_id>/followup/ - Add follow-up action
    """
    queryset = ReportFollowUp.objects.all()
    serializer_class = ReportFollowUpCreateSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def perform_create(self, serializer):
        if not self.request.user.has_permission('manage_reports'):
            raise PermissionDenied("Only Editors and Admins can add follow-ups.")
        report = get_object_or_404(Report, pk=self.kwargs['report_id'])
        serializer.save(report=report, created_by=self.request.user)


class PublicReportStatsView(generics.GenericAPIView):
    """
    GET /api/reports/stats/public/ - Public statistics for charts
    """
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        from django.db.models import Count
        from django.db.models.functions import TruncMonth
        from django.utils import timezone
        from datetime import timedelta
        
        # Cases by Category
        by_category = Report.objects.values('category').annotate(count=Count('id'))
        
        # Reports over time (last 6 months)
        six_months_ago = timezone.now() - timedelta(days=180)
        over_time = Report.objects.filter(created_at__gte=six_months_ago)\
            .annotate(month=TruncMonth('created_at'))\
            .values('month')\
            .annotate(count=Count('id'))\
            .order_by('month')
            
        return Response({
            'by_category': by_category,
            'over_time': over_time
        })


class NormalizedCallStatsView(generics.GenericAPIView):
    """
    GET /api/reports/stats/keypair/
    Consumes upstream SAUTI statistics and returns normalized key-pair JSON.
    Additive resource, safe for frontend consumption.
    """
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        try:
            from .services import fetch_normalized_call_stats
            data = fetch_normalized_call_stats()
            return Response(data)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error in NormalizedCallStatsView.get: {e}", exc_info=True)
            return Response(
                {
                    "stats": {
                        "calls_today": 0,
                        "calls_total": 0,
                        "cases_today": 0,
                        "cases_total": 0,
                        "cases_ongoing": 0
                    },
                    "calls": {},
                    "error": "Failed to fetch call statistics"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
