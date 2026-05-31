import os

from django.core.exceptions import ValidationError
from PIL import Image

from apps.accounts.models import Platform
from apps.content.models import Post, PostMedia, PostVariant

PLATFORM_CHAR_LIMITS = {
    'twitter': 280,
    'instagram': 2200,
    'linkedin': 3000,
    'facebook': 63206,
    'youtube': 5000,
    'tiktok': 2200,
}

ALLOWED_IMAGE_TYPES = {'image/jpeg', 'image/png', 'image/gif', 'image/webp'}
ALLOWED_VIDEO_TYPES = {'video/mp4', 'video/quicktime'}
MAX_IMAGE_SIZE = 10 * 1024 * 1024
MAX_VIDEO_SIZE = 100 * 1024 * 1024
MAX_MEDIA_PER_POST = 10


def validate_variant_content(platform_slug: str, content: str) -> None:
    limit = PLATFORM_CHAR_LIMITS.get(platform_slug)
    if limit and len(content) > limit:
        raise ValidationError(
            f'Content exceeds {platform_slug} character limit ({len(content)}/{limit})'
        )


def create_post(user, title, content_type, notes='', tags=None) -> Post:
    return Post.objects.create(
        user=user,
        title=title,
        content_type=content_type,
        notes=notes or '',
        tags=tags or [],
    )


def update_post(post, **fields) -> Post:
    allowed = {'title', 'content_type', 'notes', 'tags', 'status'}
    for key, value in fields.items():
        if key in allowed:
            if key == 'status':
                transition_post_status(post, value)
            else:
                setattr(post, key, value)
    post.save()
    return post


def soft_delete_post(post) -> None:
    from apps.scheduler.models import Schedule

    Schedule.objects.filter(
        post_variant__post=post,
        status=Schedule.Status.PENDING,
    ).update(status=Schedule.Status.CANCELLED)
    post.delete()


def transition_post_status(post, new_status) -> Post:
    if not post.can_transition_to(new_status):
        raise ValidationError(f'Cannot transition from {post.status} to {new_status}')
    post.status = new_status
    post.save(update_fields=['status', 'updated_at'])
    return post


def add_variant(post, platform_slug, content, metadata=None, ai_generated=False) -> PostVariant:
    validate_variant_content(platform_slug, content)
    platform = Platform.objects.get(slug=platform_slug)
    variant, _ = PostVariant.objects.update_or_create(
        post=post,
        platform=platform,
        defaults={
            'content': content,
            'platform_metadata': metadata or {},
            'ai_generated': ai_generated,
        },
    )
    return variant


def update_variant(variant, content=None, metadata=None) -> PostVariant:
    if content is not None:
        validate_variant_content(variant.platform.slug, content)
        variant.content = content
    if metadata is not None:
        variant.platform_metadata = metadata
    variant.save()
    return variant


def upload_media(post, file, alt_text='', order=0) -> PostMedia:
    if post.media.count() >= MAX_MEDIA_PER_POST:
        raise ValidationError(f'Maximum {MAX_MEDIA_PER_POST} media files per post.')

    content_type = file.content_type
    file_size = file.size

    if content_type in ALLOWED_IMAGE_TYPES:
        if file_size > MAX_IMAGE_SIZE:
            raise ValidationError('Image exceeds 10MB limit.')
        media_type = PostMedia.MediaType.IMAGE
        if content_type == 'image/gif':
            media_type = PostMedia.MediaType.GIF
        dimensions = _extract_image_dimensions(file)
    elif content_type in ALLOWED_VIDEO_TYPES:
        if file_size > MAX_VIDEO_SIZE:
            raise ValidationError('Video exceeds 100MB limit.')
        media_type = PostMedia.MediaType.VIDEO
        dimensions = {}
    else:
        raise ValidationError(f'Unsupported file type: {content_type}')

    return PostMedia.objects.create(
        post=post,
        file=file,
        media_type=media_type,
        file_size_kb=file_size // 1024,
        original_filename=file.name,
        dimensions=dimensions,
        alt_text=alt_text,
        order=order,
    )


def _extract_image_dimensions(file) -> dict:
    try:
        image = Image.open(file)
        dimensions = {'width': image.width, 'height': image.height}
        file.seek(0)
        return dimensions
    except Exception as exc:
        raise ValidationError('Invalid or corrupted image file.') from exc


def remove_media(media) -> None:
    if media.file:
        if os.path.isfile(media.file.path):
            os.remove(media.file.path)
    media.delete()


def submit_for_review(post) -> Post:
    return transition_post_status(post, Post.Status.REVIEW)


def approve_post(post, schedule_at=None) -> Post:
    post = transition_post_status(post, Post.Status.SCHEDULED)
    return post
