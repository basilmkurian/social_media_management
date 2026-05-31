from django.db import models

from core.models import BaseModel


class Schedule(BaseModel):
    """Represents when a specific PostVariant will be published via a PlatformAccount."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        DISPATCHED = 'dispatched', 'Dispatched'
        PUBLISHED = 'published', 'Published'
        FAILED = 'failed', 'Failed'
        CANCELLED = 'cancelled', 'Cancelled'
        RETRYING = 'retrying', 'Retrying'

    post_variant = models.ForeignKey(
        'content.PostVariant', on_delete=models.CASCADE, related_name='schedules'
    )
    platform_account = models.ForeignKey(
        'accounts.PlatformAccount', on_delete=models.CASCADE, related_name='schedules'
    )
    scheduled_at = models.DateTimeField(db_index=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    celery_task_id = models.CharField(max_length=255, blank=True)
    retry_count = models.PositiveSmallIntegerField(default=0)
    max_retries = models.PositiveSmallIntegerField(default=3)
    published_at = models.DateTimeField(null=True, blank=True)
    failure_reason = models.TextField(blank=True)
    platform_post_id = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = 'Schedule'
        verbose_name_plural = 'Schedules'
        ordering = ['scheduled_at']
        indexes = [
            models.Index(fields=['status', 'scheduled_at']),
            models.Index(fields=['platform_account', 'scheduled_at']),
        ]

    def __str__(self):
        return f'{self.post_variant} at {self.scheduled_at} [{self.status}]'
