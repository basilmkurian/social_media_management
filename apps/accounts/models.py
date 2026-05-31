import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from core.models import BaseModel, TimeStampedModel, UUIDPrimaryKeyModel


class UserManager(BaseUserManager):
    def create_user(self, email, username, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        if not username:
            raise ValueError('Username is required')
        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_verified', True)
        extra_fields.setdefault('is_active', True)
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        return self.create_user(email, username, password, **extra_fields)


class User(UUIDPrimaryKeyModel, TimeStampedModel, AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=50, unique=True)
    display_name = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    email_verification_token = models.UUIDField(default=uuid.uuid4, editable=False)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    objects = UserManager()

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.email} ({self.username})'


class Platform(models.Model):
    """Represents a social media platform. Seeded via migration, not user-created."""

    TWITTER = 'twitter'
    INSTAGRAM = 'instagram'
    LINKEDIN = 'linkedin'
    FACEBOOK = 'facebook'
    YOUTUBE = 'youtube'
    TIKTOK = 'tiktok'

    PLATFORM_CHOICES = [
        (TWITTER, 'Twitter / X'),
        (INSTAGRAM, 'Instagram'),
        (LINKEDIN, 'LinkedIn'),
        (FACEBOOK, 'Facebook'),
        (YOUTUBE, 'YouTube'),
        (TIKTOK, 'TikTok'),
    ]

    name = models.CharField(max_length=50)
    slug = models.CharField(max_length=20, unique=True, choices=PLATFORM_CHOICES)
    is_active = models.BooleanField(default=True)
    api_config = models.JSONField(default=dict)
    icon_url = models.URLField(blank=True)

    class Meta:
        verbose_name = 'Platform'
        verbose_name_plural = 'Platforms'
        ordering = ['name']

    def __str__(self):
        return self.name


class PlatformAccount(BaseModel):
    """A user's connected account on a specific platform. Tokens are Fernet-encrypted."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='platform_accounts')
    platform = models.ForeignKey(Platform, on_delete=models.PROTECT, related_name='accounts')
    account_handle = models.CharField(max_length=100)
    account_id = models.CharField(max_length=100)
    _access_token = models.BinaryField(db_column='access_token')
    _refresh_token = models.BinaryField(null=True, blank=True, db_column='refresh_token')
    token_expires_at = models.DateTimeField(null=True, blank=True)
    scopes_granted = models.JSONField(default=list)
    account_metadata = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    connected_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Platform Account'
        verbose_name_plural = 'Platform Accounts'
        ordering = ['-connected_at']
        unique_together = [['user', 'platform', 'account_id']]

    def __str__(self):
        return f'{self.account_handle} on {self.platform.name}'

    @property
    def access_token(self) -> str:
        return self._decrypt(self._access_token)

    @access_token.setter
    def access_token(self, raw_token: str):
        self._access_token = self._encrypt(raw_token)

    @property
    def refresh_token(self) -> str | None:
        if not self._refresh_token:
            return None
        return self._decrypt(self._refresh_token)

    @refresh_token.setter
    def refresh_token(self, raw_token: str | None):
        if raw_token is None:
            self._refresh_token = None
        else:
            self._refresh_token = self._encrypt(raw_token)

    @property
    def is_token_expired(self) -> bool:
        if not self.token_expires_at:
            return False
        from datetime import timedelta

        from django.utils import timezone

        return timezone.now() >= self.token_expires_at - timedelta(minutes=5)

    @staticmethod
    def _get_fernet():
        from cryptography.fernet import Fernet
        from django.conf import settings

        return Fernet(settings.FERNET_KEY.encode())

    def _encrypt(self, value: str) -> bytes:
        return self._get_fernet().encrypt(value.encode())

    def _decrypt(self, value: bytes) -> str:
        return self._get_fernet().decrypt(bytes(value)).decode()
