import json
import logging

from celery import shared_task
from django.db.models import F
from django.utils import timezone

from core.exceptions import PlatformError

logger = logging.getLogger('socialos')


@shared_task(bind=True, max_retries=3, autoretry_for=(PlatformError,), default_retry_delay=300)
def dispatch_post(self, schedule_id: str) -> dict:
    from apps.content.models import Post
    from apps.scheduler.models import Schedule
    from integrations.registry import get_adapter
    from services import account_service

    try:
        schedule = Schedule.objects.select_related(
            'post_variant__post',
            'post_variant__platform',
            'platform_account__platform',
        ).get(id=schedule_id)
    except Schedule.DoesNotExist:
        return {'status': 'aborted', 'reason': 'schedule not found'}

    if schedule.status != Schedule.Status.PENDING:
        return {'status': 'aborted', 'reason': f'status is {schedule.status}'}

    schedule.status = Schedule.Status.DISPATCHED
    schedule.celery_task_id = self.request.id or ''
    schedule.save(update_fields=['status', 'celery_task_id', 'updated_at'])
    logger.info(json.dumps({'event': 'dispatch_started', 'schedule_id': str(schedule_id)}))

    try:
        platform_account = schedule.platform_account
        if not platform_account.is_active:
            raise PlatformError('Platform account is inactive')

        account_service.get_valid_token(platform_account)
        adapter = get_adapter(platform_account.platform.slug)
        result = adapter.publish_post(platform_account, schedule.post_variant)

        schedule.status = Schedule.Status.PUBLISHED
        schedule.published_at = timezone.now()
        schedule.platform_post_id = result.platform_post_id
        schedule.save(update_fields=['status', 'published_at', 'platform_post_id', 'updated_at'])

        post = schedule.post_variant.post
        all_variants = post.variants.count()
        published_variants = Schedule.objects.filter(
            post_variant__post=post,
            status=Schedule.Status.PUBLISHED,
        ).count()
        if published_variants >= all_variants:
            post.status = Post.Status.PUBLISHED
            post.save(update_fields=['status', 'updated_at'])

        logger.info(json.dumps({
            'event': 'dispatch_success',
            'schedule_id': str(schedule_id),
            'platform_post_id': result.platform_post_id,
        }))
        return {'status': 'published', 'platform_post_id': result.platform_post_id}

    except PlatformError as exc:
        schedule.retry_count += 1
        if schedule.retry_count >= schedule.max_retries:
            schedule.status = Schedule.Status.FAILED
            schedule.failure_reason = str(exc)
            schedule.save(update_fields=['status', 'retry_count', 'failure_reason', 'updated_at'])
            post = schedule.post_variant.post
            post.status = Post.Status.FAILED
            post.save(update_fields=['status', 'updated_at'])
            logger.error(json.dumps({
                'event': 'dispatch_failed_final',
                'schedule_id': str(schedule_id),
                'error': str(exc),
            }))
            return {'status': 'failed', 'error': str(exc)}

        schedule.status = Schedule.Status.RETRYING
        schedule.failure_reason = str(exc)
        schedule.save(update_fields=['status', 'retry_count', 'failure_reason', 'updated_at'])
        logger.warning(json.dumps({
            'event': 'dispatch_retry',
            'schedule_id': str(schedule_id),
            'retry_count': schedule.retry_count,
        }))
        raise

    except Exception as exc:
        schedule.status = Schedule.Status.FAILED
        schedule.failure_reason = str(exc)
        schedule.save(update_fields=['status', 'failure_reason', 'updated_at'])
        post = schedule.post_variant.post
        post.status = Post.Status.FAILED
        post.save(update_fields=['status', 'updated_at'])
        logger.error(json.dumps({
            'event': 'dispatch_error',
            'schedule_id': str(schedule_id),
            'error': str(exc),
        }))
        return {'status': 'failed', 'error': str(exc)}


@shared_task(bind=True, max_retries=3, default_retry_delay=60, autoretry_for=(Exception,))
def retry_failed_schedules(self):
    from datetime import timedelta

    from apps.scheduler.models import Schedule

    cutoff = timezone.now() - timedelta(hours=24)
    schedules = Schedule.objects.filter(
        status=Schedule.Status.FAILED,
        retry_count__lt=F('max_retries'),
        scheduled_at__gte=cutoff,
    )

    for schedule in schedules:
        schedule.status = Schedule.Status.PENDING
        schedule.save(update_fields=['status', 'updated_at'])
        dispatch_post.apply_async(args=[str(schedule.id)], countdown=30)
        logger.info(json.dumps({'event': 'retry_enqueued', 'schedule_id': str(schedule.id)}))


@shared_task(bind=True, max_retries=3, default_retry_delay=60, autoretry_for=(Exception,))
def cleanup_old_tasks(self):
    from datetime import timedelta

    from django_celery_results.models import TaskResult

    cutoff = timezone.now() - timedelta(days=30)
    deleted, _ = TaskResult.objects.filter(date_done__lt=cutoff).delete()
    logger.info(json.dumps({'event': 'cleanup_old_tasks', 'deleted': deleted}))
