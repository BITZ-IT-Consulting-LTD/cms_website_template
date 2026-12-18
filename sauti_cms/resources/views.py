from django.db.models import Count, F, Q, Sum
from django.shortcuts import get_object_or_404
from rest_framework import filters, generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Resource, ResourceCategory
from .serializers import (
    ResourceListSerializer, ResourceDetailSerializer,
    ResourceCreateUpdateSerializer, ResourceCategorySerializer
)
from posts.views import IsEditorOrReadOnly


class ResourceCategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET /api/resources/categories/<id>/ - Get category
    PUT/PATCH /api/resources/categories/<id>/ - Update category (Editors/Admins only)
    DELETE /api/resources/categories/<id>/ - Delete category (Editors/Admins only)
    """
    queryset = ResourceCategory.objects.all()
    serializer_class = ResourceCategorySerializer
    permission_classes = [IsEditorOrReadOnly]
    required_permission = 'manage_resources'


class ResourceListCreateView(generics.ListCreateAPIView):
    """
    GET /api/resources/ - List all resources
    POST /api/resources/ - Create resource (Editors/Admins only)
    """
    queryset = Resource.objects.select_related('category')
    permission_classes = [IsEditorOrReadOnly]
    required_permission = 'manage_resources'
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'description']
    ordering_fields = ['published_at', 'download_count']
    ordering = ['-published_at']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by status (public sees only published)
        if not self.request.user.is_authenticated or not self.request.user.has_permission('manage_resources'):
            queryset = queryset.filter(status=Resource.Status.PUBLISHED)
        else:
            # Editors can filter by status
            status = self.request.query_params.get('status')
            if status:
                queryset = queryset.filter(status=status)
        
        # Filter by category
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category__slug=category)
        
        # Filter by language
        language = self.request.query_params.get('language')
        if language:
            queryset = queryset.filter(language=language)
        
        # Filter by featured
        is_featured = self.request.query_params.get('featured')
        if is_featured:
            queryset = queryset.filter(is_featured=True)
        
        return queryset
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ResourceCreateUpdateSerializer
        return ResourceListSerializer

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            last_updated_by=self.request.user
        )


class ResourceDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET /api/resources/<slug>/ - Get resource detail
    PUT/PATCH /api/resources/<slug>/ - Update resource (Editors/Admins only)
    DELETE /api/resources/<slug>/ - Delete resource (Admins only)
    """
    queryset = Resource.objects.select_related('category')
    lookup_field = 'slug'
    permission_classes = [IsEditorOrReadOnly]
    required_permission = 'manage_resources'
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return ResourceCreateUpdateSerializer
        return ResourceDetailSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        # Same visibility rule as the list: drafts and archived items must not
        # be readable by guessing the address.
        if not user.is_authenticated or not user.has_permission('manage_resources'):
            queryset = queryset.filter(status=Resource.Status.PUBLISHED)
        return queryset

    def perform_update(self, serializer):
        serializer.save(last_updated_by=self.request.user)


class ResourceDownloadView(APIView):
    """
    POST /api/resources/<slug>/download/ - count one download.

    Separate from the detail view, which used to add a "download" every time
    anyone, including staff opening the edit form, merely read the record.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request, slug):
        resource = get_object_or_404(Resource, slug=slug, status=Resource.Status.PUBLISHED)
        # F() so simultaneous downloads are all counted.
        Resource.objects.filter(pk=resource.pk).update(download_count=F('download_count') + 1)
        resource.refresh_from_db(fields=['download_count'])
        return Response({'download_count': resource.download_count})


class ResourceStatsView(APIView):
    """GET /api/resources/stats/ - totals across all resources, for the CMS."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        totals = Resource.objects.aggregate(
            total=Count('id'),
            published=Count('id', filter=Q(status=Resource.Status.PUBLISHED)),
            downloads=Sum('download_count'),
        )
        totals['downloads'] = totals['downloads'] or 0
        totals['categories'] = ResourceCategory.objects.count()
        return Response(totals)


class ResourceCategoryListView(generics.ListCreateAPIView):
    """
    GET /api/resources/categories/ - List categories
    POST /api/resources/categories/ - Create category (Editors/Admins only)
    """
    queryset = ResourceCategory.objects.all()
    serializer_class = ResourceCategorySerializer
    permission_classes = [IsEditorOrReadOnly]
    required_permission = 'manage_resources'
