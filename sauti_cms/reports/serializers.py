from rest_framework import serializers
from .models import Report, ReportFollowUp


def display_name(user):
    """Full name, falling back to the username when no name was entered."""
    if not user:
        return None
    return user.get_full_name() or user.username


class ReporterSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    phone = serializers.CharField(required=True)
    safe_to_contact = serializers.BooleanField(required=True)
    # The intake form has always sent this; it used to be silently dropped
    # because a plain Serializer discards undeclared keys.
    alternative_contact = serializers.CharField(
        required=False, allow_null=True, allow_blank=True
    )
    # Optional questions. Not checked here: an odd answer is left out in
    # create() instead of refusing the whole report.
    age = serializers.JSONField(required=False, allow_null=True)
    gender = serializers.JSONField(required=False, allow_null=True)
    relationship = serializers.JSONField(required=False, allow_null=True)


class ReportCreateSerializer(serializers.ModelSerializer):
    """Serializer for submitting reports (public, no auth required)"""

    intake_category = serializers.CharField(source='category')
    reporter = ReporterSerializer(write_only=True)
    affected_persons = serializers.ListField(child=serializers.DictField(), required=False)
    perpetrator_name = serializers.CharField(required=False, allow_null=True, allow_blank=True)

    class Meta:
        model = Report
        fields = [
            'intake_category', 'description', 'reporting_for',
            'location',
            # victim_location and incident_type were previously absent here, so
            # the values the intake form posted never reached the database.
            'victim_location', 'incident_type',
            'reporter', 'affected_persons', 'perpetrator_name',
        ]
        extra_kwargs = {
            'victim_location': {'required': False, 'allow_blank': True},
            'incident_type': {'required': False, 'allow_blank': True},
        }

    def validate_intake_category(self, value):
        # The form used to send PSEA as "OTHER", its only use of that value.
        # Pages still open in a browser keep doing so until they are reloaded.
        value = 'PSEA' if value == 'OTHER' else value
        if value not in Report.Category.values:
            raise serializers.ValidationError('Choose one of the listed types of case.')
        return value

    def create(self, validated_data):
        reporter_data = validated_data.pop('reporter', {})

        # Map nested reporter data to flat model fields
        validated_data['contact_name'] = reporter_data.get('name') or ''
        validated_data['contact_phone'] = reporter_data.get('phone') or ''
        validated_data['safe_to_contact'] = reporter_data.get('safe_to_contact', True)
        validated_data['alternative_contact'] = reporter_data.get('alternative_contact') or ''
        validated_data['perpetrator_name'] = (validated_data.get('perpetrator_name') or '')[:200]
        if validated_data.get('reporting_for') != Report.ReportingFor.SELF:
            gender = str(reporter_data.get('gender') or '').upper()
            if gender in Report.Gender.values:
                validated_data['reporter_gender'] = gender
            relationship = reporter_data.get('relationship')
            if relationship in Report.Relationship.values:
                validated_data['relationship_to_victim'] = relationship
            try:
                age = int(str(reporter_data.get('age')))
            except ValueError:
                age = None
            if age is not None and 0 < age <= 130:
                validated_data['reporter_age'] = age
        # Determine anonymity based on whether name is provided
        validated_data['is_anonymous'] = not bool(reporter_data.get('name'))

        # Extract first affected person's data to flat fields for admin display
        affected_persons = validated_data.get('affected_persons', [])
        if affected_persons and len(affected_persons) > 0:
            first_person = affected_persons[0]
            # Map gender field - handle both uppercase (MALE/FEMALE) and title case (Male/Female)
            gender_value = first_person.get('gender', '').upper() if first_person.get('gender') else None
            if gender_value in ['MALE', 'FEMALE', 'OTHER']:
                validated_data['reported_person_gender'] = gender_value

            # Map age field
            age_value = first_person.get('age')
            if age_value:
                try:
                    validated_data['reported_person_age'] = int(age_value)
                except (ValueError, TypeError):
                    pass  # Skip if age is not a valid integer

        return super().create(validated_data)


class ReportListSerializer(serializers.ModelSerializer):
    """Serializer for listing reports (Admin/Editor only)"""
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    assigned_to_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Report
        fields = [
            'id', 'reference_number', 'category', 'category_display',
            'status', 'status_display', 'is_anonymous', 'location',
            'assigned_to', 'assigned_to_name', 'created_at', 'updated_at',
            # contact_name backs the admin search box ("reporter name").
            'contact_name', 'reported_person_gender', 'escalated_at', 'resolved_at',
            'reporting_for', 'affected_persons', 'safe_to_contact',
            'openchs_case_id', 'incident_type', 'victim_location',
            'reported_person_age',
        ]
    
    def get_assigned_to_name(self, obj):
        return display_name(obj.assigned_to)


class ReportDetailSerializer(serializers.ModelSerializer):
    """Serializer for report detail view (Admin/Editor only)"""
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    assigned_to_name = serializers.SerializerMethodField()
    openchs_connected = serializers.SerializerMethodField()
    followups = serializers.SerializerMethodField()
    
    class Meta:
        model = Report
        fields = [
            'id', 'reference_number', 'category', 'category_display',
            'description', 'is_anonymous', 'contact_name', 'contact_phone',
            'contact_email', 'location', 'attachment', 'status',
            'status_display', 'assigned_to', 'assigned_to_name', 'notes', 'followups',
            'reported_person_age', 'reported_person_gender', 'is_self_report',
            'created_at', 'updated_at', 'resolved_at',
            'reporting_for', 'affected_persons', 'safe_to_contact',
            'alternative_contact', 'victim_location', 'incident_type',
            'perpetrator_name', 'relationship_to_victim', 'reporter_age', 'reporter_gender',
            'escalated_at', 'forwarded_to_openchs_at', 'openchs_case_id',
            'openchs_connected',
            'helpline_status', 'helpline_sent_at', 'helpline_message_id', 'helpline_error',
        ]
        read_only_fields = ['assigned_to']

    def get_assigned_to_name(self, obj):
        return display_name(obj.assigned_to)

    def get_openchs_connected(self, obj):
        """Lets the CMS say honestly whether cases are sent to the helpline."""
        from .openchs import is_configured
        return is_configured()
    
    def get_followups(self, obj):
        return ReportFollowUpSerializer(
            obj.followups.all(),
            many=True
        ).data


class ReportUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating report status (Admin/Editor only)"""
    # Optional reason given when changing status; stored as a follow-up.
    status_note = serializers.CharField(
        write_only=True, required=False, allow_blank=True, max_length=2000
    )

    class Meta:
        model = Report
        fields = [
            'status', 'assigned_to', 'notes',
            'reported_person_age', 'reported_person_gender', 'is_self_report',
            'reporting_for', 'affected_persons', 'safe_to_contact',
            'category', 'description', 'contact_name', 'contact_phone',
            'contact_email', 'location',
            'alternative_contact', 'victim_location', 'incident_type',
            'perpetrator_name', 'relationship_to_victim', 'reporter_age', 'reporter_gender',
            'openchs_case_id', 'status_note',
        ]

    def validate_assigned_to(self, user):
        if user and not (user.is_active and user.has_permission('manage_reports')):
            raise serializers.ValidationError(
                'Cases can only be assigned to active users who can manage reports.'
            )
        return user


class HelplineCaseSerializer(serializers.Serializer):
    """What staff choose when opening a helpline case from a report."""
    category_id = serializers.CharField(max_length=20)
    priority = serializers.ChoiceField(choices=['1', '2', '3'])
    gbv_related = serializers.ChoiceField(choices=['0', '1', '2'])
    plan = serializers.CharField(required=False, allow_blank=True, default='', max_length=2000)
    # Blank keeps the place only as typed, in the landmark and the narrative.
    location_id = serializers.CharField(required=False, allow_blank=True, default='', max_length=20)


class ReportFollowUpSerializer(serializers.ModelSerializer):
    """Serializer for report follow-ups"""
    created_by_name = serializers.SerializerMethodField()
    
    class Meta:
        model = ReportFollowUp
        fields = ['id', 'action_taken', 'created_by_name', 'created_at']
        read_only_fields = ['created_at']
    
    def get_created_by_name(self, obj):
        return display_name(obj.created_by)


class ReportFollowUpCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating follow-ups"""
    
    class Meta:
        model = ReportFollowUp
        # `report` is taken from the URL by the view.
        fields = ['id', 'action_taken', 'created_at']
        read_only_fields = ['created_at']
