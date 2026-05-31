import logging

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger('socialos')


@shared_task(bind=True, max_retries=3, default_retry_delay=60, autoretry_for=(Exception,))
def refresh_expired_tokens(self):
    """
    Celery beat task: runs every 30 minutes.
    Finds PlatformAccount records where token_expires_at < now + 1 hour.
    """
    from datetime import timedelta

    from apps.accounts.models import PlatformAccount
    from services import account_service

    threshold = timezone.now() + timedelta(hours=1)
    accounts = PlatformAccount.objects.filter(
        is_active=True,
        token_expires_at__isnull=False,
        token_expires_at__lt=threshold,
    )

    for account in accounts:
        try:
            account_service.refresh_platform_token(account)
            logger.info('Refreshed token for account %s', account.id)
        except Exception as exc:
            logger.error('Failed to refresh token for account %s: %s', account.id, exc)
