from django.db import models

from core.models import BaseModel


class PostMetricSnapshot(BaseModel):
    """Point-in-time metric snapshot for a published post on a specific platform."""

    schedule = models.ForeignKey(
        'scheduler.Schedule', on_delete=models.CASCADE, related_name='metric_snapshots'
    )
    captured_at = models.DateTimeField(auto_now_add=True, db_index=True)
    impressions = models.PositiveIntegerField(default=0)
    reach = models.PositiveIntegerField(default=0)
    likes = models.PositiveIntegerField(default=0)
    comments = models.PositiveIntegerField(default=0)
    shares = models.PositiveIntegerField(default=0)
    clicks = models.PositiveIntegerField(default=0)
    saves = models.PositiveIntegerField(default=0)
    engagement_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    raw_response = models.JSONField(default=dict)

    class Meta:
        verbose_name = 'Post Metric Snapshot'
        verbose_name_plural = 'Post Metric Snapshots'
        ordering = ['-captured_at']
        indexes = [
            models.Index(fields=['schedule', 'captured_at']),
        ]

    def __str__(self):
        return f'Metrics for schedule {self.schedule_id} at {self.captured_at}'
