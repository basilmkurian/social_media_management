from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.scheduler.models import Schedule
from apps.scheduler.tasks import dispatch_post
from core.exceptions import ScheduleConflictError


def create_schedule(post_variant, platform_account, scheduled_at) -> Schedule:
    if scheduled_at <= timezone.now():
        raise ValidationError('scheduled_at must be in the future.')

    if post_variant.platform_id != platform_account.platform_id:
        raise ValidationError('Post variant platform must match platform account.')

    existing = Schedule.objects.filter(
        post_variant=post_variant,
        platform_account=platform_account,
        status=Schedule.Status.PENDING,
    ).exists()
    if existing:
        raise ScheduleConflictError('A pending schedule already exists for this variant and account.')

    schedule = Schedule.objects.create(
        post_variant=post_variant,
        platform_account=platform_account,
        scheduled_at=scheduled_at,
    )

    result = dispatch_post.apply_async(args=[str(schedule.id)], eta=scheduled_at)
    schedule.celery_task_id = result.id
    schedule.save(update_fields=['celery_task_id', 'updated_at'])
    return schedule


def cancel_schedule(schedule) -> None:
    if schedule.status not in (Schedule.Status.PENDING, Schedule.Status.RETRYING):
        raise ValidationError('Only pending or retrying schedules can be cancelled.')

    if schedule.celery_task_id:
        from config.celery import app as celery_app
        celery_app.control.revoke(schedule.celery_task_id, terminate=True)

    schedule.status = Schedule.Status.CANCELLED
    schedule.save(update_fields=['status', 'updated_at'])


def retry_schedule_now(schedule) -> Schedule:
    if schedule.status != Schedule.Status.FAILED:
        raise ValidationError('Only failed schedules can be retried.')

    schedule.retry_count = 0
    schedule.status = Schedule.Status.PENDING
    schedule.failure_reason = ''
    schedule.save(update_fields=['retry_count', 'status', 'failure_reason', 'updated_at'])

    result = dispatch_post.apply_async(args=[str(schedule.id)])
    schedule.celery_task_id = result.id
    schedule.save(update_fields=['celery_task_id', 'updated_at'])
    return schedule


def get_calendar_view(user, start_date, end_date) -> dict:
    schedules = Schedule.objects.filter(
        post_variant__post__user=user,
        scheduled_at__date__gte=start_date,
        scheduled_at__date__lte=end_date,
    ).select_related('post_variant__post', 'platform_account__platform')

    calendar = {}
    for schedule in schedules:
        date_key = schedule.scheduled_at.date().isoformat()
        calendar.setdefault(date_key, []).append({
            'id': str(schedule.id),
            'title': schedule.post_variant.post.title,
            'platform': schedule.platform_account.platform.slug,
            'status': schedule.status,
            'scheduled_at': schedule.scheduled_at.isoformat(),
        })
    return calendar
