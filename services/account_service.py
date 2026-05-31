import logging
import secrets
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import QuerySet
from django.utils import timezone

from apps.accounts.models import Platform, PlatformAccount, User
from core.exceptions import TokenExpiredError, TokenRefreshError
from integrations.registry import get_adapter

logger = logging.getLogger('socialos')

# In-memory OAuth state store (production would use Redis/cache)
_oauth_states: dict[str, dict] = {}


def register_user(email: str, username: str, password: str) -> User:
    user = User.objects.create_user(email=email, username=username, password=password)
    send_mail(
        subject='Verify your SocialOS email',
        message=f'Your verification token: {user.email_verification_token}',
        from_email='noreply@socialos.local',
        recipient_list=[email],
        fail_silently=False,
    )
    return user


def verify_email(token: str) -> User:
    user = User.objects.get(email_verification_token=token)
    user.is_verified = True
    user.save(update_fields=['is_verified'])
    return user


def authenticate_user(email: str, password: str, request=None, ip_address: str | None = None) -> User:
    from django.contrib.auth import authenticate

    user = authenticate(request=request, username=email, password=password)
    if user is None:
        raise ValueError('Invalid credentials')
    if not user.is_active:
        raise ValueError('Account is inactive')
    if ip_address:
        user.last_login_ip = ip_address
        user.save(update_fields=['last_login_ip'])
    return user


def update_user_profile(user: User, **fields) -> User:
    allowed = {'display_name', 'username'}
    for key, value in fields.items():
        if key in allowed:
            setattr(user, key, value)
    user.save()
    return user


def change_password(user: User, old_password: str, new_password: str) -> None:
    if not user.check_password(old_password):
        raise ValueError('Current password is incorrect')
    user.set_password(new_password)
    user.save()


def get_connected_accounts(user: User) -> QuerySet[PlatformAccount]:
    return PlatformAccount.objects.filter(user=user, is_active=True).select_related('platform')


def initiate_oauth(user: User, platform_slug: str) -> dict:
    platform = Platform.objects.get(slug=platform_slug, is_active=True)
    state = secrets.token_urlsafe(32)
    _oauth_states[state] = {'user_id': str(user.id), 'platform_slug': platform_slug}

    if platform_slug == Platform.TWITTER:
        params = {
            'response_type': 'code',
            'client_id': settings.TWITTER_API_KEY,
            'redirect_uri': 'http://localhost:8000/api/v1/platforms/callback/',
            'scope': 'tweet.read tweet.write users.read offline.access',
            'state': state,
            'code_challenge': secrets.token_urlsafe(32),
            'code_challenge_method': 'S256',
        }
        auth_url = f'https://twitter.com/i/oauth2/authorize?{urlencode(params)}'
    elif platform_slug == Platform.LINKEDIN:
        params = {
            'response_type': 'code',
            'client_id': settings.LINKEDIN_CLIENT_ID,
            'redirect_uri': 'http://localhost:8000/api/v1/platforms/callback/',
            'scope': 'r_liteprofile r_emailaddress w_member_social',
            'state': state,
        }
        auth_url = f'https://www.linkedin.com/oauth/v2/authorization?{urlencode(params)}'
    elif platform_slug == Platform.INSTAGRAM:
        params = {
            'client_id': settings.INSTAGRAM_APP_ID,
            'redirect_uri': 'http://localhost:8000/api/v1/platforms/callback/',
            'scope': 'user_profile,user_media',
            'response_type': 'code',
            'state': state,
        }
        auth_url = f'https://api.instagram.com/oauth/authorize?{urlencode(params)}'
    else:
        raise ValueError(f'OAuth not configured for platform: {platform_slug}')

    return {'auth_url': auth_url, 'state': state, 'platform': platform.slug}


def handle_oauth_callback(state: str, code: str, **token_data) -> PlatformAccount:
    if state not in _oauth_states:
        raise ValueError('Invalid OAuth state')

    oauth_data = _oauth_states.pop(state)
    user = User.objects.get(id=oauth_data['user_id'])
    platform_slug = oauth_data['platform_slug']

    return connect_platform_account(
        user=user,
        platform_slug=platform_slug,
        access_token=token_data.get('access_token', code),
        refresh_token=token_data.get('refresh_token'),
        token_expires_at=token_data.get('token_expires_at'),
        account_handle=token_data.get('account_handle', f'user_{user.username}'),
        account_id=token_data.get('account_id', f'{platform_slug}_{user.id}'),
        scopes=token_data.get('scopes', []),
    )


def connect_platform_account(
    user,
    platform_slug,
    access_token,
    refresh_token,
    token_expires_at,
    account_handle,
    account_id,
    scopes,
) -> PlatformAccount:
    platform = Platform.objects.get(slug=platform_slug)
    account, created = PlatformAccount.objects.get_or_create(
        user=user,
        platform=platform,
        account_id=account_id,
        defaults={
            'account_handle': account_handle,
            'scopes_granted': scopes,
        },
    )
    account.access_token = access_token
    account.refresh_token = refresh_token
    account.token_expires_at = token_expires_at
    account.account_handle = account_handle
    account.scopes_granted = scopes
    account.is_active = True
    account.is_deleted = False
    account.deleted_at = None
    account.save()
    return account


def disconnect_platform_account(user, platform_account_id) -> None:
    account = PlatformAccount.objects.get(id=platform_account_id, user=user)
    account.delete()


def refresh_platform_token(platform_account: PlatformAccount) -> PlatformAccount:
    try:
        adapter = get_adapter(platform_account.platform.slug)
        return adapter.refresh_token(platform_account)
    except NotImplementedError:
        raise TokenRefreshError(f'Token refresh not implemented for {platform_account.platform.slug}')
    except Exception as exc:
        raise TokenRefreshError(str(exc)) from exc


def get_valid_token(platform_account: PlatformAccount) -> str:
    if platform_account.is_token_expired:
        platform_account = refresh_platform_token(platform_account)
    if not platform_account.access_token:
        raise TokenExpiredError('No valid access token available')
    platform_account.last_used_at = timezone.now()
    platform_account.save(update_fields=['last_used_at'])
    return platform_account.access_token


def get_account_status(platform_account: PlatformAccount) -> dict:
    return {
        'id': str(platform_account.id),
        'platform': platform_account.platform.slug,
        'account_handle': platform_account.account_handle,
        'is_active': platform_account.is_active,
        'is_token_expired': platform_account.is_token_expired,
        'token_expires_at': platform_account.token_expires_at,
        'scopes_granted': platform_account.scopes_granted,
        'connected_at': platform_account.connected_at,
        'last_used_at': platform_account.last_used_at,
    }
