from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    'refresh-expired-tokens': {
        'task': 'apps.accounts.tasks.refresh_expired_tokens',
        'schedule': crontab(minute='*/30'),
    },
    'retry-failed-schedules': {
        'task': 'apps.scheduler.tasks.retry_failed_schedules',
        'schedule': crontab(minute='*/10'),
    },
    'cleanup-old-tasks': {
        'task': 'apps.scheduler.tasks.cleanup_old_tasks',
        'schedule': crontab(hour=2, minute=0),
    },
}
