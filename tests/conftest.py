import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Platform
from tests.factories import PlatformAccountFactory, PostFactory, UserFactory


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return UserFactory(is_verified=True, password='TestPass1!')


@pytest.fixture
def unverified_user(db):
    return UserFactory(is_verified=False, password='TestPass1!')


@pytest.fixture
def auth_client(api_client, user):
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')
    return api_client


@pytest.fixture
def platform_twitter(db):
    return Platform.objects.get_or_create(
        slug='twitter', defaults={'name': 'Twitter / X', 'is_active': True}
    )[0]


@pytest.fixture
def platform_account(db, user, platform_twitter):
    return PlatformAccountFactory(user=user, platform=platform_twitter)


@pytest.fixture
def post(db, user):
    return PostFactory(user=user, status='draft')
