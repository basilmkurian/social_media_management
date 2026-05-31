from datetime import timedelta

from cryptography.fernet import Fernet
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import Platform
from tests.factories import PostFactory, UserFactory


@override_settings(
    FERNET_KEY=Fernet.generate_key().decode(),
    CELERY_TASK_ALWAYS_EAGER=True,
    RATELIMIT_ENABLE=False,
    CACHES={
        'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
        'session': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
    },
)
class ContentViewsTestCase(APITestCase):
    def setUp(self):
        self.user = UserFactory(is_verified=True, password='TestPass1!')
        Platform.objects.get_or_create(slug='twitter', defaults={'name': 'Twitter / X', 'is_active': True})
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')

    def test_create_post(self):
        response = self.client.post('/api/v1/posts/', {
            'title': 'Test Post',
            'content_type': 'text',
            'variants': [{'platform_slug': 'twitter', 'content': 'Hello!'}],
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'Test Post')

    def test_list_posts(self):
        PostFactory(user=self.user)
        response = self.client.get('/api/v1/posts/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_submit_post(self):
        post = PostFactory(user=self.user, status='draft')
        response = self.client.post(f'/api/v1/posts/{post.id}/submit/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'review')

    def test_unauthenticated_returns_401(self):
        self.client.credentials()
        response = self.client.get('/api/v1/posts/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
