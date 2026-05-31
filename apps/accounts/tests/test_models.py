from cryptography.fernet import Fernet
from django.test import TestCase, override_settings

from apps.accounts.models import Platform, PlatformAccount
from tests.factories import PlatformAccountFactory, UserFactory


@override_settings(FERNET_KEY=Fernet.generate_key().decode())
class PlatformAccountModelTestCase(TestCase):
    def setUp(self):
        self.user = UserFactory()
        self.platform = Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)

    def test_token_encryption(self):
        account = PlatformAccount(user=self.user, platform=self.platform, account_handle='@test', account_id='123')
        account.access_token = 'plaintext_token'
        account.save()
        stored = PlatformAccount.all_objects.get(id=account.id)._access_token
        self.assertNotEqual(stored, b'plaintext_token')
        account.refresh_from_db()
        self.assertEqual(account.access_token, 'plaintext_token')

    def test_is_token_expired(self):
        from django.utils import timezone
        from datetime import timedelta

        account = PlatformAccountFactory(user=self.user, platform=self.platform)
        account.token_expires_at = timezone.now() + timedelta(minutes=3)
        account.save()
        self.assertTrue(account.is_token_expired)

    def test_str(self):
        account = PlatformAccountFactory(user=self.user, platform=self.platform)
        self.assertIn('@', str(account))
