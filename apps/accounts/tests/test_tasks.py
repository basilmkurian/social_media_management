from datetime import timedelta
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import Platform
from apps.accounts.tasks import refresh_expired_tokens
from tests.factories import PlatformAccountFactory, UserFactory


@override_settings(
    FERNET_KEY=Fernet.generate_key().decode(),
    CELERY_TASK_ALWAYS_EAGER=True,
    CACHES={
        'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
        'session': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
    },
)
class RefreshTokensTaskTestCase(TestCase):
    def setUp(self):
        self.user = UserFactory()
        self.platform = Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)
        self.account = PlatformAccountFactory(
            user=self.user,
            platform=self.platform,
            token_expires_at=timezone.now() + timedelta(minutes=30),
        )

    @patch('services.account_service.refresh_platform_token')
    def test_refresh_expired_tokens(self, mock_refresh):
        mock_refresh.return_value = self.account
        refresh_expired_tokens()
        mock_refresh.assert_called_once()
