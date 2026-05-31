from unittest.mock import MagicMock, patch

from cryptography.fernet import Fernet
from django.test import TestCase, override_settings

from core.exceptions import PlatformError
from integrations.base import AccountMetrics, PublishResult
from integrations.instagram import InstagramAdapter
from integrations.linkedin import LinkedInAdapter
from integrations.registry import get_adapter
from integrations.twitter import TwitterAdapter
from tests.factories import PlatformAccountFactory, PostVariantFactory, UserFactory


@override_settings(
    FERNET_KEY=Fernet.generate_key().decode(),
    TWITTER_API_KEY='key',
    TWITTER_API_SECRET='secret',
)
class IntegrationsTestCase(TestCase):
    def setUp(self):
        from apps.accounts.models import Platform
        self.user = UserFactory()
        self.platform = Platform.objects.create(name='Twitter / X', slug='twitter', is_active=True)
        self.account = PlatformAccountFactory(user=self.user, platform=self.platform)
        self.variant = PostVariantFactory(post__user=self.user, platform=self.platform, content='Hello')

    def test_twitter_validate_content(self):
        adapter = TwitterAdapter()
        errors = adapter.validate_content(self.variant)
        self.assertEqual(errors, [])

    def test_twitter_validate_content_too_long(self):
        adapter = TwitterAdapter()
        self.variant.content = 'x' * 300
        errors = adapter.validate_content(self.variant)
        self.assertTrue(len(errors) > 0)

    def test_instagram_not_implemented(self):
        adapter = InstagramAdapter()
        with self.assertRaises(NotImplementedError):
            adapter.publish_post(self.account, self.variant)

    def test_linkedin_not_implemented(self):
        adapter = LinkedInAdapter()
        with self.assertRaises(NotImplementedError):
            adapter.delete_post(self.account, '123')

    @patch('integrations.twitter.tweepy.Client')
    def test_twitter_publish_post(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_response = MagicMock()
        mock_response.data = {'id': '999'}
        mock_client.create_tweet.return_value = mock_response

        adapter = TwitterAdapter()
        result = adapter.publish_post(self.account, self.variant)
        self.assertTrue(result.success)
        self.assertEqual(result.platform_post_id, '999')

    @patch('integrations.twitter.tweepy.Client')
    def test_twitter_fetch_metrics(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_user = MagicMock()
        mock_user.data.public_metrics = {
            'followers_count': 100,
            'following_count': 50,
            'tweet_count': 25,
        }
        mock_client.get_me.return_value = mock_user

        adapter = TwitterAdapter()
        metrics = adapter.fetch_account_metrics(self.account)
        self.assertEqual(metrics.followers, 100)

    @patch('integrations.twitter.tweepy.Client')
    def test_twitter_delete_post(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        adapter = TwitterAdapter()
        self.assertTrue(adapter.delete_post(self.account, '123'))

    def test_registry_get_adapter(self):
        self.assertIsInstance(get_adapter('twitter'), TwitterAdapter)
