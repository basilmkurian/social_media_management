import logging
from datetime import timedelta

import requests
import tweepy
from django.conf import settings
from django.utils import timezone

from core.exceptions import PlatformError
from integrations.base import AccountMetrics, BasePlatformAdapter, PublishResult

logger = logging.getLogger('socialos')


class TwitterAdapter(BasePlatformAdapter):
    """Twitter/X v2 API adapter using tweepy."""

    def _get_client(self, platform_account) -> tweepy.Client:
        return tweepy.Client(
            access_token=platform_account.access_token,
            consumer_key=settings.TWITTER_API_KEY,
            consumer_secret=settings.TWITTER_API_SECRET,
        )

    def _get_api_v1(self, platform_account):
        auth = tweepy.OAuth1UserHandler(
            settings.TWITTER_API_KEY,
            settings.TWITTER_API_SECRET,
            platform_account.access_token,
            platform_account.refresh_token or '',
        )
        return tweepy.API(auth)

    def publish_post(self, platform_account, post_variant) -> PublishResult:
        try:
            client = self._get_client(platform_account)
            media_ids = []

            post = post_variant.post
            if post.media.exists():
                api_v1 = self._get_api_v1(platform_account)
                for media in post.media.filter(media_type__in=['image', 'gif']):
                    media_file = media.file.open('rb')
                    uploaded = api_v1.media_upload(filename=media.original_filename, file=media_file)
                    media_ids.append(uploaded.media_id)
                    media_file.close()

            kwargs = {'text': post_variant.content}
            if media_ids:
                kwargs['media_ids'] = media_ids

            response = client.create_tweet(**kwargs)
            tweet_id = str(response.data['id'])
            url = f'https://twitter.com/i/web/status/{tweet_id}'

            return PublishResult(
                success=True,
                platform_post_id=tweet_id,
                url=url,
                raw_response={'data': response.data},
            )
        except tweepy.TweepyException as exc:
            raise PlatformError(f'Twitter API error: {exc}') from exc

    def delete_post(self, platform_account, platform_post_id: str) -> bool:
        try:
            client = self._get_client(platform_account)
            client.delete_tweet(platform_post_id)
            return True
        except tweepy.TweepyException as exc:
            raise PlatformError(f'Twitter delete error: {exc}') from exc

    def fetch_account_metrics(self, platform_account) -> AccountMetrics:
        try:
            client = self._get_client(platform_account)
            user = client.get_me(user_fields=['public_metrics'])
            metrics = user.data.public_metrics
            return AccountMetrics(
                followers=metrics.get('followers_count', 0),
                following=metrics.get('following_count', 0),
                posts_count=metrics.get('tweet_count', 0),
                avg_engagement_rate=0.0,
                raw_response={'public_metrics': metrics},
            )
        except tweepy.TweepyException as exc:
            raise PlatformError(f'Twitter metrics error: {exc}') from exc

    def refresh_token(self, platform_account):
        if not platform_account.refresh_token:
            raise PlatformError('No refresh token available')

        try:
            response = requests.post(
                'https://api.twitter.com/2/oauth2/token',
                data={
                    'grant_type': 'refresh_token',
                    'refresh_token': platform_account.refresh_token,
                    'client_id': settings.TWITTER_API_KEY,
                },
                auth=(settings.TWITTER_API_KEY, settings.TWITTER_API_SECRET),
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            platform_account.access_token = data['access_token']
            if 'refresh_token' in data:
                platform_account.refresh_token = data['refresh_token']
            expires_in = data.get('expires_in', 7200)
            platform_account.token_expires_at = timezone.now() + timedelta(seconds=expires_in)
            platform_account.save()
            return platform_account
        except requests.RequestException as exc:
            raise PlatformError(f'Twitter token refresh error: {exc}') from exc

    def validate_content(self, post_variant) -> list[str]:
        errors = []
        if len(post_variant.content) > 280:
            errors.append(
                f'Content exceeds Twitter 280 character limit ({len(post_variant.content)} chars)'
            )
        return errors
