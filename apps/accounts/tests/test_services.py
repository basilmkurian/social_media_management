from datetime import timedelta
from unittest.mock import MagicMock, patch

from cryptography.fernet import Fernet
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import Platform
from core.exceptions import TokenRefreshError
from integrations.registry import get_adapter
from services import account_service
from tests.factories import PlatformAccountFactory, UserFactory


@override_settings(
    FERNET_KEY=Fernet.generate_key().decode(),
    TWITTER_API_KEY='test_key',
    TWITTER_API_SECRET='test_secret',
    LINKEDIN_CLIENT_ID='li_id',
    INSTAGRAM_APP_ID='ig_id',
)
class AccountServiceTestCase(TestCase):
    def setUp(self):
        self.user = UserFactory(is_verified=True)
        self.platform = Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)

    def test_register_user(self):
        user = account_service.register_user('new@test.com', 'newuser', 'TestPass1!')
        self.assertEqual(user.email, 'new@test.com')

    def test_verify_email(self):
        user = UserFactory(is_verified=False)
        verified = account_service.verify_email(str(user.email_verification_token))
        self.assertTrue(verified.is_verified)

    def test_get_connected_accounts(self):
        PlatformAccountFactory(user=self.user, platform=self.platform)
        accounts = account_service.get_connected_accounts(self.user)
        self.assertEqual(accounts.count(), 1)

    def test_connect_platform_account(self):
        account = account_service.connect_platform_account(
            user=self.user,
            platform_slug='twitter',
            access_token='token123',
            refresh_token='refresh123',
            token_expires_at=timezone.now() + timedelta(hours=1),
            account_handle='@test',
            account_id='12345',
            scopes=['tweet.read'],
        )
        self.assertEqual(account.account_handle, '@test')
        self.assertNotEqual(account._access_token, b'token123')

    def test_disconnect_platform_account(self):
        account = PlatformAccountFactory(user=self.user, platform=self.platform)
        account_service.disconnect_platform_account(self.user, account.id)
        account.refresh_from_db()
        self.assertTrue(account.is_deleted)

    def test_initiate_oauth_twitter(self):
        result = account_service.initiate_oauth(self.user, 'twitter')
        self.assertIn('auth_url', result)
        self.assertIn('twitter.com', result['auth_url'])

    def test_get_account_status(self):
        account = PlatformAccountFactory(user=self.user, platform=self.platform)
        status = account_service.get_account_status(account)
        self.assertEqual(status['platform'], 'twitter')

    def test_get_valid_token(self):
        account = PlatformAccountFactory(
            user=self.user,
            platform=self.platform,
            token_expires_at=timezone.now() + timedelta(hours=2),
        )
        token = account_service.get_valid_token(account)
        self.assertEqual(token, 'test_access_token')

    def test_get_adapter(self):
        adapter = get_adapter('twitter')
        self.assertEqual(adapter.__class__.__name__, 'TwitterAdapter')

    def test_get_adapter_unknown(self):
        with self.assertRaises(ValueError):
            get_adapter('unknown')

    @patch('integrations.twitter.TwitterAdapter.refresh_token')
    def test_refresh_platform_token(self, mock_refresh):
        account = PlatformAccountFactory(user=self.user, platform=self.platform)
        mock_refresh.return_value = account
        result = account_service.refresh_platform_token(account)
        self.assertEqual(result, account)

    def test_refresh_platform_token_not_implemented(self):
        platform = Platform.objects.create(name='Instagram', slug='instagram', is_active=True)
        account = PlatformAccountFactory(user=self.user, platform=platform)
        with self.assertRaises(TokenRefreshError):
            account_service.refresh_platform_token(account)
