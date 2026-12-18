from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import SiteSetting, GlobalSettings, OrganizationProfile
from .serializers import SiteSettingSerializer, GlobalSettingsSerializer, OrganizationProfileSerializer

class CanEditSettingsOrReadOnly(permissions.BasePermission):
    """
    Public read. Writing used to need only a login, so a Viewer could change the
    hotline number or social links; it now needs a content or settings role.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        user = request.user
        return user.is_authenticated and (
            user.has_permission('manage_settings') or user.has_permission('manage_site_content')
        )


# DEPRECATED: This viewset is deprecated and will be removed in a future version.
class SiteSettingViewSet(viewsets.ModelViewSet):
    queryset = SiteSetting.objects.all()
    serializer_class = SiteSettingSerializer
    permission_classes = [CanEditSettingsOrReadOnly]
    lookup_field = 'key' # Allow lookup by key

    def get_queryset(self):
        queryset = super().get_queryset()
        page = self.request.query_params.get('page', None)
        if page is not None:
            queryset = queryset.filter(page=page)
        return queryset


class GlobalSettingsView(APIView):
    """
    API endpoint to manage global site settings.
    Provides GET and PUT methods for the singleton GlobalSettings object.
    """
    permission_classes = [CanEditSettingsOrReadOnly]

    def get(self, request, *args, **kwargs):
        try:
            settings, created = GlobalSettings.objects.get_or_create()
            serializer = GlobalSettingsSerializer(settings)
            return Response(serializer.data)
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error in GlobalSettingsView.get: {e}", exc_info=True)
            return Response(
                {"detail": "An error occurred while fetching settings."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, *args, **kwargs):
        settings, created = GlobalSettings.objects.get_or_create()
        serializer = GlobalSettingsSerializer(settings, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OrganizationProfileView(APIView):
    """
    API endpoint to manage organization profile.
    Provides GET and PUT methods for the singleton OrganizationProfile object.
    """
    permission_classes = [CanEditSettingsOrReadOnly]

    def get(self, request, *args, **kwargs):
        profile, created = OrganizationProfile.objects.get_or_create()
        serializer = OrganizationProfileSerializer(profile, context={'request': request})
        return Response(serializer.data)

    def put(self, request, *args, **kwargs):
        profile, created = OrganizationProfile.objects.get_or_create()
        serializer = OrganizationProfileSerializer(profile, data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
