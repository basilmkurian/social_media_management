from django.urls import path

from apps.content.views import (
    PostApproveView,
    PostDetailView,
    PostListCreateView,
    PostMediaDeleteView,
    PostMediaUploadView,
    PostSubmitView,
    PostVariantListCreateView,
)

urlpatterns = [
    path('', PostListCreateView.as_view(), name='post-list-create'),
    path('<uuid:post_id>/', PostDetailView.as_view(), name='post-detail'),
    path('<uuid:post_id>/submit/', PostSubmitView.as_view(), name='post-submit'),
    path('<uuid:post_id>/approve/', PostApproveView.as_view(), name='post-approve'),
    path('<uuid:post_id>/variants/', PostVariantListCreateView.as_view(), name='post-variants'),
    path('<uuid:post_id>/media/', PostMediaUploadView.as_view(), name='post-media-upload'),
    path(
        '<uuid:post_id>/media/<uuid:media_id>/',
        PostMediaDeleteView.as_view(),
        name='post-media-delete',
    ),
]
