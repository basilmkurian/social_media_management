from datetime import timedelta
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import Platform
from services import schedule_service
from apps.scheduler.models import Schedule
from tests.factories import PlatformAccountFactory, PostVariantFactory, UserFactory


@override_settings(
    FERNET_KEY=Fernet.generate_key().decode(),
    CELERY_TASK_ALWAYS_EAGER=True,
    CACHES={
        'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
        'session': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
    },
)
class ScheduleModelTestCase(TestCase):
    def setUp(self):
        self.user = UserFactory()
        self.platform = Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)
        self.account = PlatformAccountFactory(user=self.user, platform=self.platform)
        self.variant = PostVariantFactory(
            post__user=self.user,
            platform=self.platform,
            content='Test tweet',
        )

    @patch('services.schedule_service.dispatch_post.apply_async')
    def test_create_schedule(self, mock_apply):
        mock_apply.return_value = type('R', (), {'id': 'task-123'})()
        scheduled_at = timezone.now() + timedelta(hours=1)
        schedule = schedule_service.create_schedule(
            self.variant, self.account, scheduled_at
        )
        self.assertEqual(schedule.status, Schedule.Status.PENDING)
        mock_apply.assert_called_once()

    def test_schedule_str(self):
        schedule = Schedule.objects.create(
            post_variant=self.variant,
            platform_account=self.account,
            scheduled_at=timezone.now() + timedelta(hours=1),
        )
        self.assertIn('pending', str(schedule).lower())
