from rest_framework import serializers
from reports.models import Report
from .models import FeedbackMessage

class FeedbackMessageSerializer(serializers.ModelSerializer):
    reviewed_by_name = serializers.SerializerMethodField()
    needs_urgent_attention = serializers.ReadOnlyField()
    report_reference = serializers.CharField(source='report.reference_number', read_only=True, default=None)

    class Meta:
        model = FeedbackMessage
        # is_processed is now included so "Mark as reviewed" (a PATCH of
        # is_processed) actually persists instead of being silently dropped.
        fields = [
            'id', 'name', 'email', 'message', 'submitted_at',
            'is_processed', 'is_archived', 'reviewed_at', 'reviewed_by', 'reviewed_by_name',
            'needs_urgent_attention', 'report', 'report_reference',
        ]
        read_only_fields = ['id', 'submitted_at', 'reviewed_at', 'reviewed_by', 'reviewed_by_name', 'report']

    def get_reviewed_by_name(self, obj):
        if not obj.reviewed_by:
            return None
        return obj.reviewed_by.get_full_name() or obj.reviewed_by.username

    def validate_message(self, value):
        if not value.strip():
            raise serializers.ValidationError("Message cannot be empty.")
        return value


class FeedbackToReportSerializer(serializers.Serializer):
    """What staff fill in when they turn a message into a case."""
    category = serializers.ChoiceField(choices=Report.Category.choices)
    reporting_for = serializers.ChoiceField(
        choices=Report.ReportingFor.choices, default=Report.ReportingFor.UNSPECIFIED
    )
    contact_phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default='')
    location = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')
    notes = serializers.CharField(max_length=2000, required=False, allow_blank=True, default='')


class FeedbackCreateSerializer(serializers.ModelSerializer):
    """Public submission serializer — only accepts the submitter's own fields.

    Deliberately excludes is_processed / is_archived / reviewed_* so an anonymous
    POST to the AllowAny create endpoint cannot self-mark a message reviewed or
    archived (which would hide it from the accountability queue).
    """

    class Meta:
        model = FeedbackMessage
        fields = ['id', 'name', 'email', 'message', 'submitted_at']
        read_only_fields = ['id', 'submitted_at']

    def validate_message(self, value):
        if not value.strip():
            raise serializers.ValidationError("Message cannot be empty.")
        return value
