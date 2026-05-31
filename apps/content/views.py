from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.content.models import Post, PostMedia, PostVariant
from apps.content.serializers import (
    ApprovePostSerializer,
    MediaUploadSerializer,
    PostCreateSerializer,
    PostSerializer,
    PostUpdateSerializer,
    VariantCreateSerializer,
)
from core.permissions import IsObjectOwner, IsVerifiedUser
from services import content_service


class PostListCreateView(APIView):
    permission_classes = [IsVerifiedUser]

    def get(self, request):
        posts = Post.objects.filter(user=request.user)
        status_filter = request.query_params.get('status')
        content_type = request.query_params.get('content_type')
        tags = request.query_params.get('tags')
        if status_filter:
            posts = posts.filter(status=status_filter)
        if content_type:
            posts = posts.filter(content_type=content_type)
        if tags:
            posts = posts.filter(tags__contains=[tags])
        return Response(PostSerializer(posts, many=True).data)

    def post(self, request):
        serializer = PostCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        post = content_service.create_post(
            user=request.user,
            title=data['title'],
            content_type=data['content_type'],
            notes=data.get('notes', ''),
            tags=data.get('tags', []),
        )
        for variant_data in data.get('variants', []):
            content_service.add_variant(
                post=post,
                platform_slug=variant_data['platform_slug'],
                content=variant_data['content'],
                metadata=variant_data.get('platform_metadata', {}),
                ai_generated=variant_data.get('ai_generated', False),
            )
        return Response(PostSerializer(post).data, status=status.HTTP_201_CREATED)


class PostDetailView(APIView):
    permission_classes = [IsVerifiedUser, IsObjectOwner]

    def get_object(self, request, post_id):
        return Post.objects.get(id=post_id, user=request.user)

    def get(self, request, post_id):
        post = self.get_object(request, post_id)
        self.check_object_permissions(request, post)
        return Response(PostSerializer(post).data)

    def patch(self, request, post_id):
        post = self.get_object(request, post_id)
        self.check_object_permissions(request, post)
        serializer = PostUpdateSerializer(post, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        post = content_service.update_post(post, **serializer.validated_data)
        return Response(PostSerializer(post).data)

    def delete(self, request, post_id):
        post = self.get_object(request, post_id)
        self.check_object_permissions(request, post)
        content_service.soft_delete_post(post)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PostSubmitView(APIView):
    permission_classes = [IsVerifiedUser, IsObjectOwner]

    def post(self, request, post_id):
        post = Post.objects.get(id=post_id, user=request.user)
        self.check_object_permissions(request, post)
        post = content_service.submit_for_review(post)
        return Response(PostSerializer(post).data)


class PostApproveView(APIView):
    permission_classes = [IsVerifiedUser, IsObjectOwner]

    def post(self, request, post_id):
        post = Post.objects.get(id=post_id, user=request.user)
        self.check_object_permissions(request, post)
        serializer = ApprovePostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = content_service.approve_post(post, serializer.validated_data.get('schedule_at'))
        return Response(PostSerializer(post).data)


class PostVariantListCreateView(APIView):
    permission_classes = [IsVerifiedUser, IsObjectOwner]

    def get(self, request, post_id):
        post = Post.objects.get(id=post_id, user=request.user)
        self.check_object_permissions(request, post)
        from apps.content.serializers import PostVariantSerializer
        variants = PostVariant.objects.filter(post=post)
        return Response(PostVariantSerializer(variants, many=True).data)

    def post(self, request, post_id):
        post = Post.objects.get(id=post_id, user=request.user)
        self.check_object_permissions(request, post)
        serializer = VariantCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        variant = content_service.add_variant(post=post, **serializer.validated_data)
        from apps.content.serializers import PostVariantSerializer
        return Response(PostVariantSerializer(variant).data, status=status.HTTP_201_CREATED)


class PostMediaUploadView(APIView):
    permission_classes = [IsVerifiedUser, IsObjectOwner]

    def post(self, request, post_id):
        post = Post.objects.get(id=post_id, user=request.user)
        self.check_object_permissions(request, post)
        serializer = MediaUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        media = content_service.upload_media(post=post, **serializer.validated_data)
        from apps.content.serializers import PostMediaSerializer
        return Response(PostMediaSerializer(media).data, status=status.HTTP_201_CREATED)


class PostMediaDeleteView(APIView):
    permission_classes = [IsVerifiedUser, IsObjectOwner]

    def delete(self, request, post_id, media_id):
        post = Post.objects.get(id=post_id, user=request.user)
        self.check_object_permissions(request, post)
        media = PostMedia.objects.get(id=media_id, post=post)
        content_service.remove_media(media)
        return Response(status=status.HTTP_204_NO_CONTENT)
