from datetime import timedelta
from unittest.mock import MagicMock, patch

from cryptography.fernet import Fernet
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import Platform
from apps.scheduler.models import Schedule
from tests.factories import PlatformAccountFactory, PostVariantFactory, UserFactory


@override_settings(
    FERNET_KEY=Fernet.generate_key().decode(),
    CELERY_TASK_ALWAYS_EAGER=True,
    RATELIMIT_ENABLE=False,
    CACHES={
        'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
        'session': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
    },
)
class ScheduleViewsTestCase(APITestCase):
    def setUp(self):
        self.user = UserFactory(is_verified=True, password='TestPass1!')
        self.platform = Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)
        self.account = PlatformAccountFactory(user=self.user, platform=self.platform)
        self.variant = PostVariantFactory(post__user=self.user, platform=self.platform)
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')

    @patch('services.schedule_service.dispatch_post.apply_async')
    def test_create_schedule(self, mock_apply):
        mock_apply.return_value = MagicMock(id='task-abc')
        scheduled_at = (timezone.now() + timedelta(hours=2)).isoformat()
        response = self.client.post('/api/v1/schedules/', {
            'post_variant_id': str(self.variant.id),
            'platform_account_id': str(self.account.id),
            'scheduled_at': scheduled_at,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_list_schedules(self):
        Schedule.objects.create(
            post_variant=self.variant,
            platform_account=self.account,
            scheduled_at=timezone.now() + timedelta(hours=1),
        )
        response = self.client.get('/api/v1/schedules/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
