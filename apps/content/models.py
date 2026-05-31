from django.db import models

from apps.accounts.models import User
from core.models import BaseModel


class Post(BaseModel):
    """A canonical post. Platform-specific content lives in PostVariant."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        REVIEW = 'review', 'Awaiting Review'
        SCHEDULED = 'scheduled', 'Scheduled'
        PUBLISHED = 'published', 'Published'
        FAILED = 'failed', 'Failed'
        CANCELLED = 'cancelled', 'Cancelled'

    class ContentType(models.TextChoices):
        TEXT = 'text', 'Text Only'
        IMAGE = 'image', 'Image'
        VIDEO = 'video', 'Video'
        CAROUSEL = 'carousel', 'Carousel'
        STORY = 'story', 'Story'
        THREAD = 'thread', 'Thread'

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    title = models.CharField(max_length=200)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True
    )
    content_type = models.CharField(
        max_length=20, choices=ContentType.choices, default=ContentType.TEXT
    )
    notes = models.TextField(blank=True)
    tags = models.JSONField(default=list)

    class Meta:
        verbose_name = 'Post'
        verbose_name_plural = 'Posts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['user', 'created_at']),
        ]

    def __str__(self):
        return f'[{self.status}] {self.title}'

    def can_transition_to(self, new_status: str) -> bool:
        allowed = {
            'draft': ['review', 'cancelled'],
            'review': ['draft', 'scheduled', 'cancelled'],
            'scheduled': ['cancelled', 'published', 'failed'],
            'published': [],
            'failed': ['draft'],
            'cancelled': ['draft'],
        }
        return new_status in allowed.get(self.status, [])


class PostVariant(BaseModel):
    """Platform-specific version of a Post."""

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='variants')
    platform = models.ForeignKey(
        'accounts.Platform', on_delete=models.PROTECT, related_name='post_variants'
    )
    content = models.TextField()
    platform_metadata = models.JSONField(default=dict)
    ai_generated = models.BooleanField(default=False)
    ai_generation_prompt = models.TextField(blank=True)
    character_count = models.IntegerField(default=0)

    class Meta:
        verbose_name = 'Post Variant'
        verbose_name_plural = 'Post Variants'
        unique_together = [['post', 'platform']]
        ordering = ['platform__name']

    def save(self, *args, **kwargs):
        self.character_count = len(self.content)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.post.title} → {self.platform.name}'


class PostMedia(BaseModel):
    """Media files attached to a Post."""

    class MediaType(models.TextChoices):
        IMAGE = 'image', 'Image'
        VIDEO = 'video', 'Video'
        GIF = 'gif', 'GIF'

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='media')
    file = models.FileField(upload_to='media/%Y/%m/%d/')
    media_type = models.CharField(max_length=10, choices=MediaType.choices)
    file_size_kb = models.PositiveIntegerField()
    original_filename = models.CharField(max_length=255)
    dimensions = models.JSONField(default=dict)
    alt_text = models.CharField(max_length=500, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = 'Post Media'
        verbose_name_plural = 'Post Media'
        ordering = ['order', 'created_at']

    def __str__(self):
        return f'{self.media_type} for {self.post.title}'
