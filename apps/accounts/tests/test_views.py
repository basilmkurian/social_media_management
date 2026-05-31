from datetime import timedelta

from cryptography.fernet import Fernet
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Platform, PlatformAccount, User
from tests.factories import UserFactory


@override_settings(
    FERNET_KEY=Fernet.generate_key().decode(),
    CELERY_TASK_ALWAYS_EAGER=True,
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    AXES_ENABLED=True,
    AXES_FAILURE_LIMIT=5,
    AXES_COOLOFF_TIME=timedelta(minutes=30),
    AXES_USERNAME_FORM_FIELD='email',
    RATELIMIT_ENABLE=False,
    CACHES={
        'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
        'session': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
    },
)
class AuthViewsTestCase(APITestCase):
    def setUp(self):
        Platform.objects.get_or_create(slug='twitter', defaults={'name': 'Twitter / X', 'is_active': True})

    def test_register_valid(self):
        response = self.client.post('/api/v1/auth/register/', {
            'email': 'new@example.com',
            'username': 'newuser',
            'password': 'TestPass1!',
            'password_confirm': 'TestPass1!',
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email='new@example.com').exists())

    def test_register_duplicate_email(self):
        UserFactory(email='dup@example.com', username='dup1')
        response = self.client.post('/api/v1/auth/register/', {
            'email': 'dup@example.com',
            'username': 'dup2',
            'password': 'TestPass1!',
            'password_confirm': 'TestPass1!',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_weak_password(self):
        response = self.client.post('/api/v1/auth/register/', {
            'email': 'weak@example.com',
            'username': 'weakuser',
            'password': 'weak',
            'password_confirm': 'weak',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_unverified(self):
        user = UserFactory(is_verified=False, password='TestPass1!')
        response = self.client.post('/api/v1/auth/login/', {
            'email': user.email,
            'password': 'TestPass1!',
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_login_wrong_password(self):
        user = UserFactory(is_verified=True, password='TestPass1!')
        response = self.client.post('/api/v1/auth/login/', {
            'email': user.email,
            'password': 'WrongPass1!',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_axes_lockout(self):
        user = UserFactory(is_verified=True, password='TestPass1!')
        for _ in range(5):
            self.client.post('/api/v1/auth/login/', {
                'email': user.email,
                'password': 'WrongPass1!',
            })
        response = self.client.post('/api/v1/auth/login/', {
            'email': user.email,
            'password': 'WrongPass1!',
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_verify_email(self):
        user = UserFactory(is_verified=False)
        response = self.client.post('/api/v1/auth/verify-email/', {
            'token': str(user.email_verification_token),
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.is_verified)

    def test_refresh_token_rotation(self):
        user = UserFactory(is_verified=True, password='TestPass1!')
        refresh = RefreshToken.for_user(user)
        old_refresh = str(refresh)
        response = self.client.post('/api/v1/auth/token/refresh/', {'refresh': old_refresh})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('refresh', response.data)
        self.assertNotEqual(response.data['refresh'], old_refresh)

    def test_me_requires_auth(self):
        response = self.client.get('/api/v1/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
