from datetime import timedelta
from unittest.mock import MagicMock, patch

from cryptography.fernet import Fernet
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import Platform
from apps.scheduler.models import Schedule
from apps.scheduler.tasks import dispatch_post, retry_failed_schedules
from integrations.base import PublishResult
from tests.factories import PlatformAccountFactory, PostVariantFactory, UserFactory


@override_settings(
    FERNET_KEY=Fernet.generate_key().decode(),
    CELERY_TASK_ALWAYS_EAGER=True,
    CACHES={
        'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
        'session': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
    },
)
class DispatchPostTaskTestCase(TestCase):
    def setUp(self):
        self.user = UserFactory()
        self.platform = Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)
        self.account = PlatformAccountFactory(user=self.user, platform=self.platform)
        self.variant = PostVariantFactory(post__user=self.user, platform=self.platform)
        self.schedule = Schedule.objects.create(
            post_variant=self.variant,
            platform_account=self.account,
            scheduled_at=timezone.now() + timedelta(hours=1),
            status=Schedule.Status.PENDING,
        )

    @patch('integrations.registry.get_adapter')
    @patch('services.account_service.get_valid_token')
    def test_dispatch_post_success(self, mock_token, mock_get_adapter):
        mock_token.return_value = 'valid_token'
        mock_adapter = MagicMock()
        mock_adapter.publish_post.return_value = PublishResult(
            success=True, platform_post_id='tweet123', url='https://twitter.com/x/123'
        )
        mock_get_adapter.return_value = mock_adapter

        result = dispatch_post(str(self.schedule.id))
        self.assertEqual(result['status'], 'published')
        self.schedule.refresh_from_db()
        self.assertEqual(self.schedule.status, Schedule.Status.PUBLISHED)
        mock_adapter.publish_post.assert_called_once()

    @patch('integrations.registry.get_adapter')
    @patch('services.account_service.get_valid_token')
    def test_dispatch_post_aborts_if_not_pending(self, mock_token, mock_get_adapter):
        self.schedule.status = Schedule.Status.PUBLISHED
        self.schedule.save()
        result = dispatch_post(str(self.schedule.id))
        self.assertEqual(result['status'], 'aborted')
        mock_get_adapter.assert_not_called()
