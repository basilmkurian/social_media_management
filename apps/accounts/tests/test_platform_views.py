from datetime import timedelta
from unittest.mock import patch

from cryptography.fernet import Fernet
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import Platform
from tests.factories import PlatformAccountFactory, UserFactory


@override_settings(
    FERNET_KEY=Fernet.generate_key().decode(),
    CELERY_TASK_ALWAYS_EAGER=True,
    RATELIMIT_ENABLE=False,
    TWITTER_API_KEY='key',
    CACHES={
        'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
        'session': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
    },
)
class PlatformViewsTestCase(APITestCase):
    def setUp(self):
        self.user = UserFactory(is_verified=True, password='TestPass1!')
        self.platform = Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')

    def test_list_platforms(self):
        response = self.client.get('/api/v1/platforms/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_connected_accounts(self):
        PlatformAccountFactory(user=self.user, platform=self.platform)
        response = self.client.get('/api/v1/platforms/connected/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_connect_platform(self):
        response = self.client.post('/api/v1/platforms/connect/', {'platform_slug': 'twitter'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('auth_url', response.data)

    def test_oauth_callback(self):
        connect = self.client.post('/api/v1/platforms/connect/', {'platform_slug': 'twitter'})
        state = connect.data['state']
        response = self.client.post('/api/v1/platforms/callback/', {
            'state': state,
            'code': 'auth_code',
            'access_token': 'token',
            'refresh_token': 'refresh',
            'account_handle': '@me',
            'account_id': '999',
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_disconnect_platform(self):
        account = PlatformAccountFactory(user=self.user, platform=self.platform)
        response = self.client.delete(f'/api/v1/platforms/disconnect/{account.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_platform_status(self):
        account = PlatformAccountFactory(
            user=self.user,
            platform=self.platform,
            token_expires_at=timezone.now() + timedelta(hours=1),
        )
        response = self.client.get(f'/api/v1/platforms/{account.id}/status/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('is_token_expired', response.data)
