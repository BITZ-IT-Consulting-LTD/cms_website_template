from django.urls import path
from .views import (
    ResourceListCreateView, ResourceDetailView,
    ResourceCategoryListView, ResourceCategoryDetailView,
    ResourceDownloadView, ResourceStatsView
)
from cms.views import HistoryAPIView
from .models import Resource

app_name = 'resources'

urlpatterns = [
    path('', ResourceListCreateView.as_view(), name='resource-list'),
    path('categories/', ResourceCategoryListView.as_view(), name='category-list'),
    path('categories/<int:pk>/', ResourceCategoryDetailView.as_view(), name='category-detail'),
    path('stats/', ResourceStatsView.as_view(), name='resource-stats'),
    path('<slug:slug>/download/', ResourceDownloadView.as_view(), name='resource-download'),
    path('<slug:slug>/', ResourceDetailView.as_view(), name='resource-detail'),
    path('<int:pk>/history/', HistoryAPIView.as_view(model=Resource), name='resource-history'),
]
