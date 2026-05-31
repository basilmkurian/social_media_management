from rest_framework import serializers

from apps.content.models import Post, PostMedia, PostVariant
from services import content_service


class PostVariantSerializer(serializers.ModelSerializer):
    platform = serializers.CharField(source='platform.slug', read_only=True)
    platform_slug = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = PostVariant
        fields = [
            'id', 'platform', 'platform_slug', 'content', 'platform_metadata',
            'ai_generated', 'ai_generation_prompt', 'character_count', 'created_at',
        ]
        read_only_fields = ['id', 'character_count', 'created_at']


class PostMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = PostMedia
        fields = [
            'id', 'file', 'media_type', 'file_size_kb', 'original_filename',
            'dimensions', 'alt_text', 'order', 'created_at',
        ]
        read_only_fields = ['id', 'media_type', 'file_size_kb', 'original_filename', 'dimensions', 'created_at']


class PostSerializer(serializers.ModelSerializer):
    variants = PostVariantSerializer(many=True, read_only=True)
    media = PostMediaSerializer(many=True, read_only=True)

    class Meta:
        model = Post
        fields = [
            'id', 'title', 'status', 'content_type', 'notes', 'tags',
            'variants', 'media', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'status', 'created_at', 'updated_at']


class PostCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    content_type = serializers.ChoiceField(choices=Post.ContentType.choices)
    notes = serializers.CharField(required=False, allow_blank=True, default='')
    tags = serializers.ListField(child=serializers.CharField(), required=False, default=list)
    variants = serializers.ListField(child=serializers.DictField(), required=False, default=list)


class PostUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = ['title', 'content_type', 'notes', 'tags', 'status']


class VariantCreateSerializer(serializers.Serializer):
    platform_slug = serializers.CharField()
    content = serializers.CharField()
    platform_metadata = serializers.JSONField(required=False, default=dict)
    ai_generated = serializers.BooleanField(required=False, default=False)


class MediaUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    alt_text = serializers.CharField(required=False, allow_blank=True, default='')
    order = serializers.IntegerField(required=False, default=0)

    def validate_file(self, value):
        content_service.upload_media  # ensure module loaded
        content_type = value.content_type
        if content_type not in content_service.ALLOWED_IMAGE_TYPES | content_service.ALLOWED_VIDEO_TYPES:
            raise serializers.ValidationError(f'Unsupported file type: {content_type}')
        if content_type in content_service.ALLOWED_IMAGE_TYPES:
            if value.size > content_service.MAX_IMAGE_SIZE:
                raise serializers.ValidationError('Image exceeds 10MB limit.')
            try:
                from PIL import Image
                Image.open(value).verify()
                value.seek(0)
            except Exception as exc:
                raise serializers.ValidationError('Invalid or corrupted image.') from exc
        elif value.size > content_service.MAX_VIDEO_SIZE:
            raise serializers.ValidationError('Video exceeds 100MB limit.')
        return value


class ApprovePostSerializer(serializers.Serializer):
    schedule_at = serializers.DateTimeField(required=False)
