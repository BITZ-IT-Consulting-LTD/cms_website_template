from django.urls import path
from .views import (
    PostListCreateView, PostDetailView,
    CategoryListView, CategoryDetailView, TagListView,
    PostImageListCreateView, PostImageDetailView,
    PostPreviewTokenView, ContentImageUploadView
)
from cms.views import HistoryAPIView
from .models import Post

app_name = 'posts'

urlpatterns = [
    # Categories and Tags (must come before slug patterns)
    path('categories/', CategoryListView.as_view(), name='category-list'),
    path('categories/<int:pk>/', CategoryDetailView.as_view(), name='category-detail'),
    path('tags/', TagListView.as_view(), name='tag-list'),

    # Pictures placed inside the post text (must come before slug patterns)
    path('content-images/', ContentImageUploadView.as_view(), name='content-image-upload'),

    # Gallery images (must come before slug patterns; keyed by numeric post id)
    path('<int:post_id>/images/', PostImageListCreateView.as_view(), name='post-image-list'),
    path('<int:post_id>/images/<int:pk>/', PostImageDetailView.as_view(), name='post-image-detail'),

    # Posts
    path('', PostListCreateView.as_view(), name='post-list'),
    path('<slug:slug>/preview-token/', PostPreviewTokenView.as_view(), name='post-preview-token'),
    path('<slug:slug>/', PostDetailView.as_view(), name='post-detail'),
    path('<int:pk>/history/', HistoryAPIView.as_view(model=Post), name='post-history'),
]
