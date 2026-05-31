from rest_framework import serializers

from apps.scheduler.models import Schedule


class ScheduleSerializer(serializers.ModelSerializer):
    post_title = serializers.CharField(source='post_variant.post.title', read_only=True)
    platform = serializers.CharField(source='platform_account.platform.slug', read_only=True)

    class Meta:
        model = Schedule
        fields = [
            'id', 'post_title', 'platform', 'scheduled_at', 'status',
            'retry_count', 'max_retries', 'published_at', 'failure_reason',
            'platform_post_id', 'created_at',
        ]
        read_only_fields = fields


class ScheduleCreateSerializer(serializers.Serializer):
    post_variant_id = serializers.UUIDField()
    platform_account_id = serializers.UUIDField()
    scheduled_at = serializers.DateTimeField()
