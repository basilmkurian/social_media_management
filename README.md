# SocialOS — Phase 1: Foundation
### Cursor AI Agent Build Specification

> **How to use this file:**  
> Attach this file to your Cursor chat. Start each session by saying:  
> *"Follow the SocialOS Phase 1 spec. Build Step [N]: [title]."*  
> Work through steps sequentially. Each step is self-contained and produces runnable, tested code.

---

## Project Overview

**SocialOS** is a personal social media management platform that lets one user (you) connect, manage, schedule, and automate posts across multiple social media platforms — with an AI agent layer for content generation and insights.

**Phase 1 Goal:** Build the complete backend foundation — project scaffold, authentication, data models, platform token vault, post management, scheduling, Celery task dispatch, platform adapter interface, and security hardening. No AI agents yet. No frontend yet.

**Stack:**
- Python 3.11+
- Django 5.x + Django REST Framework
- MySQL 8.x (primary DB)
- Redis 7.x (cache + Celery broker)
- Celery 5.x + django-celery-beat
- Docker + Docker Compose (local dev)
- pytest + pytest-django (tests)

---

## Non-Negotiable Code Rules (apply to every file)

1. **No stubs, no placeholders.** Every function must be fully implemented.
2. **Services layer is mandatory.** Views never contain business logic. All logic lives in `services/`.
3. **All models inherit from `BaseModel`** (`core/models.py`) — UUID pk, created_at, updated_at.
4. **All endpoints require authentication** unless explicitly stated otherwise (register, login).
5. **OAuth tokens are always Fernet-encrypted** before hitting the database. Never store plaintext tokens.
6. **All Celery tasks must have** `autoretry_for`, `max_retries`, `default_retry_delay`, and `bind=True`.
7. **Every model must have** `__str__`, `Meta.verbose_name`, `Meta.verbose_name_plural`, `Meta.ordering`.
8. **DRF serializers validate everything.** Never trust raw input.
9. **All secrets come from env vars.** Never hardcode credentials.
10. **Write tests for every service function and every endpoint.**

---

## Directory Structure

Produce exactly this layout. Do not deviate.

```
socialos/
├── config/
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── __init__.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── accounts/
│   │   ├── migrations/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── models.py          # User, Platform, PlatformAccount
│   │   ├── views.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   ├── tasks.py           # refresh_expired_tokens Celery task
│   │   └── tests/
│   │       ├── __init__.py
│   │       ├── test_models.py
│   │       ├── test_views.py
│   │       └── test_tasks.py
│   ├── content/
│   │   ├── migrations/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── models.py          # Post, PostVariant, PostMedia
│   │   ├── views.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── tests/
│   │       ├── __init__.py
│   │       ├── test_models.py
│   │       └── test_views.py
│   ├── scheduler/
│   │   ├── migrations/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── models.py          # Schedule
│   │   ├── views.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   ├── tasks.py           # dispatch_post, retry_failed_schedules
│   │   ├── beat_schedule.py
│   │   └── tests/
│   │       ├── __init__.py
│   │       ├── test_models.py
│   │       ├── test_tasks.py
│   │       └── test_views.py
│   └── analytics/
│       ├── migrations/
│       ├── __init__.py
│       ├── admin.py
│       └── models.py          # PostMetricSnapshot (schema only, no jobs yet)
├── services/
│   ├── __init__.py
│   ├── account_service.py
│   ├── content_service.py
│   └── schedule_service.py
├── integrations/
│   ├── __init__.py
│   ├── base.py                # BasePlatformAdapter ABC
│   ├── twitter.py             # TwitterAdapter
│   ├── instagram.py           # InstagramAdapter (stub with NotImplementedError)
│   ├── linkedin.py            # LinkedInAdapter (stub with NotImplementedError)
│   └── registry.py            # slug → adapter class
├── core/
│   ├── __init__.py
│   ├── models.py              # UUIDPrimaryKeyModel, TimeStampedModel, SoftDeleteModel, BaseModel
│   ├── exceptions.py
│   ├── permissions.py
│   ├── pagination.py
│   └── middleware.py
├── tests/
│   └── conftest.py            # shared pytest fixtures
├── requirements/
│   ├── base.txt
│   ├── development.txt
│   └── production.txt
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── Makefile
└── manage.py
```

---

## Requirements Files

### `requirements/base.txt`
```
Django==5.1.4
djangorestframework==3.15.2
djangorestframework-simplejwt==5.3.1
social-auth-app-django==5.4.2
django-environ==0.11.2
django-cors-headers==4.6.0
django-filter==24.3
django-axes==7.0.1
django-ratelimit==4.1.0
django-auditlog==3.0.0
django-celery-beat==2.7.0
django-celery-results==2.5.1
celery==5.4.0
redis==5.2.0
mysqlclient==2.2.4
cryptography==43.0.3
Pillow==11.0.0
tweepy==4.14.0
sentry-sdk==2.19.2
gunicorn==23.0.0
```

### `requirements/development.txt`
```
-r base.txt
pytest==8.3.4
pytest-django==4.9.0
pytest-cov==6.0.0
factory-boy==3.3.1
faker==33.1.0
django-debug-toolbar==4.4.6
ipython==8.30.0
black==24.10.0
flake8==7.1.1
```

### `requirements/production.txt`
```
-r base.txt
django-storages==1.14.4
boto3==1.35.82
```

---

## Step 1 — Django Project + Split Settings

**Files to produce:**
- `manage.py`
- `config/__init__.py`
- `config/wsgi.py`
- `config/asgi.py`
- `config/urls.py`
- `config/settings/__init__.py`
- `config/settings/base.py`
- `config/settings/development.py`
- `config/settings/production.py`
- `.env.example`
- `.gitignore`

### `config/settings/base.py` — Full specification

```python
# Use django-environ to read all values from env.
# DJANGO_SETTINGS_MODULE must be set to config.settings.development or production

# --- Apps ---
DJANGO_APPS = [...standard Django apps...]
THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'django_filters',
    'axes',
    'auditlog',
    'django_celery_beat',
    'django_celery_results',
    'social_django',
]
LOCAL_APPS = [
    'apps.accounts',
    'apps.content',
    'apps.scheduler',
    'apps.analytics',
    'core',
]

# --- Database ---
# MySQL with strict mode, connection pooling via CONN_MAX_AGE=60
DATABASES = { 'default': env.db('DATABASE_URL') }

# --- Cache ---
# Redis. Two caches: 'default' (db=0) and 'session' (db=1)
CACHES = {
    'default': { 'BACKEND': 'django.core.cache.backends.redis.RedisCache', 'LOCATION': env('REDIS_URL') },
    'session': { 'BACKEND': 'django.core.cache.backends.redis.RedisCache', 'LOCATION': env('REDIS_SESSION_URL') },
}

# --- Auth ---
AUTH_USER_MODEL = 'accounts.User'
AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]

# --- REST Framework ---
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework_simplejwt.authentication.JWTAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': { 'anon': '20/min', 'user': '200/min' },
    'DEFAULT_PAGINATION_CLASS': 'core.pagination.StandardResultsPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_FILTER_BACKENDS': ['django_filters.rest_framework.DjangoFilterBackend'],
    'EXCEPTION_HANDLER': 'core.exceptions.custom_exception_handler',
}

# --- JWT ---
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# --- Celery ---
CELERY_BROKER_URL = env('REDIS_URL')
CELERY_RESULT_BACKEND = 'django-db'
CELERY_RESULT_EXTENDED = True
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'Asia/Kolkata'
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'
CELERY_TASK_ALWAYS_EAGER = False  # override in tests

# --- Axes (brute-force protection) ---
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=30)
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_CALLABLE = 'core.exceptions.axes_lockout_response'
AXES_ENABLE_ADMIN = True

# --- Fernet ---
FERNET_KEY = env('FERNET_KEY')  # generate with: Fernet.generate_key()

# --- Logging ---
# Structured JSON logging. Console handler in dev. File + Sentry in prod.
LOGGING = { ... }  # full dict config

# --- Django Auditlog ---
AUDITLOG_INCLUDE_ALL_MODELS = False  # opt-in per model
```

### `config/settings/production.py` — Security additions

```python
# All of these must be explicitly set:
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = 'DENY'
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# CSP headers via middleware (manual, no extra lib needed):
# Content-Security-Policy: default-src 'self'; img-src 'self' data:; script-src 'self'
```

### `.env.example`

```env
DJANGO_SETTINGS_MODULE=config.settings.development
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DATABASE_URL=mysql://socialos:password@localhost:3306/socialos_db
REDIS_URL=redis://localhost:6379/0
REDIS_SESSION_URL=redis://localhost:6379/1

FERNET_KEY=your-fernet-key-here

# Social Platform Credentials
TWITTER_API_KEY=
TWITTER_API_SECRET=
TWITTER_BEARER_TOKEN=

INSTAGRAM_APP_ID=
INSTAGRAM_APP_SECRET=

LINKEDIN_CLIENT_ID=
LINKEDIN_CLIENT_SECRET=

SENTRY_DSN=

CORS_ALLOWED_ORIGINS=http://localhost:5173
```

### `config/urls.py`

```python
# Root URL conf — all API routes versioned under /api/v1/
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('apps.accounts.urls.auth')),
    path('api/v1/platforms/', include('apps.accounts.urls.platforms')),
    path('api/v1/posts/', include('apps.content.urls')),
    path('api/v1/schedules/', include('apps.scheduler.urls')),
]
```

---

## Step 2 — Core Base Models

**File:** `core/models.py`

### Exact model definitions:

```python
class UUIDPrimaryKeyModel(models.Model):
    """Replaces auto-increment integer PK with UUID."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    class Meta:
        abstract = True

class TimeStampedModel(models.Model):
    """Adds created_at and updated_at to any model."""
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        abstract = True

class SoftDeleteManager(models.Manager):
    """Default manager excludes soft-deleted records."""
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)

class AllObjectsManager(models.Manager):
    """Manager that includes soft-deleted records."""
    pass

class SoftDeleteModel(models.Model):
    """Adds soft-delete capability. Calling .delete() sets is_deleted=True."""
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    objects = SoftDeleteManager()
    all_objects = AllObjectsManager()

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted', 'deleted_at'])

    def hard_delete(self):
        super().delete()

    class Meta:
        abstract = True

class BaseModel(UUIDPrimaryKeyModel, TimeStampedModel, SoftDeleteModel):
    """Base class for all SocialOS models."""
    class Meta:
        abstract = True
```

**Also produce in `core/`:**

- `core/exceptions.py` — `PlatformError`, `TokenExpiredError`, `TokenRefreshError`, `ScheduleConflictError`, `custom_exception_handler` (DRF exception handler), `axes_lockout_response`
- `core/permissions.py` — `IsVerifiedUser(BasePermission)`, `IsObjectOwner(BasePermission)` 
- `core/pagination.py` — `StandardResultsPagination` with page_size=20, max_page_size=100
- `core/middleware.py` — `RequestLoggingMiddleware` (logs method, path, user_id, response status, duration in ms as structured JSON), `SecurityHeadersMiddleware` (injects CSP and other security headers)

---

## Step 3 — Custom User Model + JWT Auth

**Files:**
- `apps/accounts/models.py` (User model)
- `apps/accounts/serializers.py`
- `apps/accounts/views.py`
- `apps/accounts/urls/auth.py`
- `apps/accounts/tests/test_views.py`

### User Model

```python
class User(UUIDPrimaryKeyModel, TimeStampedModel, AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=50, unique=True)
    display_name = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)  # email verification
    email_verification_token = models.UUIDField(default=uuid.uuid4, editable=False)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    objects = UserManager()  # custom manager with create_user and create_superuser

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.email} ({self.username})"
```

### Auth Endpoints

| Method | URL | Auth required | Description |
|--------|-----|--------------|-------------|
| POST | `/api/v1/auth/register/` | No | Register with email + username + password. Sends verification email (console backend in dev). |
| POST | `/api/v1/auth/verify-email/` | No | Accepts token UUID, sets is_verified=True. |
| POST | `/api/v1/auth/login/` | No | Returns access + refresh JWT. Tracked by Axes. |
| POST | `/api/v1/auth/logout/` | Yes | Blacklists refresh token. |
| POST | `/api/v1/auth/token/refresh/` | No | Rotate refresh token. |
| GET | `/api/v1/auth/me/` | Yes (IsVerifiedUser) | Returns current user profile. |
| PATCH | `/api/v1/auth/me/` | Yes (IsVerifiedUser) | Update display_name, username. |
| POST | `/api/v1/auth/change-password/` | Yes | Validates old password, sets new one. |

### Serializer rules:
- `RegisterSerializer`: validate email uniqueness, password minimum 8 chars + complexity (1 upper, 1 digit, 1 special), password confirm field
- `LoginSerializer`: validate credentials, check is_active, return user object (not tokens — view handles tokens)
- Never expose `password_hash`, `email_verification_token`, or any internal fields

### Test coverage required:
- Register with valid data → 201
- Register with duplicate email → 400
- Register with weak password → 400
- Login with unverified email → 403
- Login with wrong password → 400 (and axes counter increments)
- 5 failed logins → account locked → 403 with lockout message
- Verify email with valid token → 200, is_verified=True
- Refresh token rotates → old token blacklisted

---

## Step 4 — Platform + PlatformAccount + Token Vault

**Files:**
- `apps/accounts/models.py` (add Platform, PlatformAccount)
- `apps/accounts/serializers.py` (add platform serializers)
- `apps/accounts/views.py` (add platform views)
- `apps/accounts/urls/platforms.py`
- `apps/accounts/tasks.py`
- `services/account_service.py`

### Platform Model

```python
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
    api_config = models.JSONField(default=dict)  # rate limits, media constraints per platform
    icon_url = models.URLField(blank=True)

    class Meta:
        verbose_name = 'Platform'
        verbose_name_plural = 'Platforms'
        ordering = ['name']

    def __str__(self):
        return self.name
```

### PlatformAccount Model (Token Vault)

```python
class PlatformAccount(BaseModel):
    """A user's connected account on a specific platform. Tokens are Fernet-encrypted."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='platform_accounts')
    platform = models.ForeignKey(Platform, on_delete=models.PROTECT, related_name='accounts')
    account_handle = models.CharField(max_length=100)      # @username or page name
    account_id = models.CharField(max_length=100)          # platform's native user/page ID
    _access_token = models.BinaryField(db_column='access_token')    # Fernet-encrypted
    _refresh_token = models.BinaryField(null=True, blank=True, db_column='refresh_token')
    token_expires_at = models.DateTimeField(null=True, blank=True)
    scopes_granted = models.JSONField(default=list)        # list of OAuth scopes
    account_metadata = models.JSONField(default=dict)      # follower count, avatar URL, etc.
    is_active = models.BooleanField(default=True)
    connected_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Platform Account'
        verbose_name_plural = 'Platform Accounts'
        ordering = ['-connected_at']
        unique_together = [['user', 'platform', 'account_id']]

    # --- Token encryption/decryption ---
    @property
    def access_token(self) -> str:
        """Decrypt and return access token."""
        return self._decrypt(self._access_token)

    @access_token.setter
    def access_token(self, raw_token: str):
        """Encrypt and store access token."""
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
        return timezone.now() >= self.token_expires_at - timedelta(minutes=5)  # 5-min buffer

    @staticmethod
    def _get_fernet() -> Fernet:
        from django.conf import settings
        return Fernet(settings.FERNET_KEY.encode())

    def _encrypt(self, value: str) -> bytes:
        return self._get_fernet().encrypt(value.encode())

    def _decrypt(self, value: bytes) -> str:
        return self._get_fernet().decrypt(bytes(value)).decode()
```

### Platform Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/v1/platforms/` | List all active platforms |
| GET | `/api/v1/platforms/connected/` | List user's connected PlatformAccounts |
| POST | `/api/v1/platforms/connect/` | Initiate OAuth (returns auth URL) |
| POST | `/api/v1/platforms/callback/` | Handle OAuth callback, store encrypted tokens |
| DELETE | `/api/v1/platforms/disconnect/<account_id>/` | Soft-delete PlatformAccount |
| GET | `/api/v1/platforms/<account_id>/status/` | Token validity, expiry, scopes |

### `services/account_service.py` — Full functions required:

```python
def get_connected_accounts(user: User) -> QuerySet[PlatformAccount]: ...
def connect_platform_account(user, platform_slug, access_token, refresh_token, token_expires_at, account_handle, account_id, scopes) -> PlatformAccount: ...
def disconnect_platform_account(user, platform_account_id) -> None: ...
def refresh_platform_token(platform_account: PlatformAccount) -> PlatformAccount: ...
def get_valid_token(platform_account: PlatformAccount) -> str: ...  # auto-refreshes if expired
```

### `apps/accounts/tasks.py`

```python
@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def refresh_expired_tokens(self):
    """
    Celery beat task: runs every 30 minutes.
    Finds PlatformAccount records where token_expires_at < now + 1 hour.
    Calls account_service.refresh_platform_token() for each.
    Logs success/failure. Does not raise — individual failures are swallowed and logged.
    """
```

---

## Step 5 — Post + PostVariant + PostMedia

**Files:**
- `apps/content/models.py`
- `apps/content/serializers.py`
- `apps/content/views.py`
- `apps/content/urls.py`
- `services/content_service.py`

### Post Model

```python
class Post(BaseModel):
    """
    A canonical post. Platform-specific content lives in PostVariant.
    Status flows: draft → review → scheduled → published | failed
    """
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        REVIEW = 'review', 'Awaiting Review'
        SCHEDULED = 'scheduled', 'Scheduled'
        PUBLISHED = 'published', 'Published'
        FAILED = 'failed', 'Failed'
        CANCELLED = 'cancelled', 'Cancelled'

    class ContentType(models.TextChoices):
        TEXT = 'text', 'Text Only'
        IMAGE = 'image', 'Image'
        VIDEO = 'video', 'Video'
        CAROUSEL = 'carousel', 'Carousel'
        STORY = 'story', 'Story'
        THREAD = 'thread', 'Thread'

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    title = models.CharField(max_length=200)            # internal label, not published
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True)
    content_type = models.CharField(max_length=20, choices=ContentType.choices, default=ContentType.TEXT)
    notes = models.TextField(blank=True)                # internal notes
    tags = models.JSONField(default=list)               # internal tag list for filtering

    class Meta:
        verbose_name = 'Post'
        verbose_name_plural = 'Posts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['user', 'created_at']),
        ]

    def __str__(self):
        return f"[{self.status}] {self.title}"

    def can_transition_to(self, new_status: str) -> bool:
        """Validate status FSM transitions."""
        allowed = {
            'draft': ['review', 'cancelled'],
            'review': ['draft', 'scheduled', 'cancelled'],
            'scheduled': ['cancelled', 'published', 'failed'],
            'published': [],   # terminal
            'failed': ['draft'],
            'cancelled': ['draft'],
        }
        return new_status in allowed.get(self.status, [])
```

### PostVariant Model

```python
class PostVariant(BaseModel):
    """
    Platform-specific version of a Post.
    One Post can have multiple variants (one per platform).
    """
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='variants')
    platform = models.ForeignKey('accounts.Platform', on_delete=models.PROTECT, related_name='post_variants')
    content = models.TextField()                            # actual text to publish
    platform_metadata = models.JSONField(default=dict)     # hashtags, alt text, link, etc.
    ai_generated = models.BooleanField(default=False)      # True if content was AI-generated
    ai_generation_prompt = models.TextField(blank=True)    # the prompt used
    character_count = models.IntegerField(default=0)       # auto-calculated on save

    class Meta:
        verbose_name = 'Post Variant'
        verbose_name_plural = 'Post Variants'
        unique_together = [['post', 'platform']]
        ordering = ['platform__name']

    def save(self, *args, **kwargs):
        self.character_count = len(self.content)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.post.title} → {self.platform.name}"
```

### PostMedia Model

```python
class PostMedia(BaseModel):
    """
    Media files attached to a Post.
    File validation: type, size, dimensions happen at serializer level.
    """
    class MediaType(models.TextChoices):
        IMAGE = 'image', 'Image'
        VIDEO = 'video', 'Video'
        GIF = 'gif', 'GIF'

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='media')
    file = models.FileField(upload_to='media/%Y/%m/%d/')
    media_type = models.CharField(max_length=10, choices=MediaType.choices)
    file_size_kb = models.PositiveIntegerField()
    original_filename = models.CharField(max_length=255)
    dimensions = models.JSONField(default=dict)            # {width: int, height: int}
    alt_text = models.CharField(max_length=500, blank=True)
    order = models.PositiveSmallIntegerField(default=0)   # for carousel ordering

    class Meta:
        verbose_name = 'Post Media'
        verbose_name_plural = 'Post Media'
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"{self.media_type} for {self.post.title}"
```

### Content Endpoints

| Method | URL | Permission | Description |
|--------|-----|-----------|-------------|
| GET | `/api/v1/posts/` | IsVerifiedUser | List user's posts. Filter by status, content_type, tags. |
| POST | `/api/v1/posts/` | IsVerifiedUser | Create post with variants and media in one request. |
| GET | `/api/v1/posts/<id>/` | IsObjectOwner | Retrieve post with variants and media. |
| PATCH | `/api/v1/posts/<id>/` | IsObjectOwner | Update post. Validates status transitions. |
| DELETE | `/api/v1/posts/<id>/` | IsObjectOwner | Soft delete. Cancels any pending schedules. |
| POST | `/api/v1/posts/<id>/submit/` | IsObjectOwner | draft → review transition. |
| POST | `/api/v1/posts/<id>/approve/` | IsObjectOwner | review → scheduled. Requires schedule_at. |
| GET | `/api/v1/posts/<id>/variants/` | IsObjectOwner | List platform variants. |
| POST | `/api/v1/posts/<id>/variants/` | IsObjectOwner | Add/update a platform variant. |
| POST | `/api/v1/posts/<id>/media/` | IsObjectOwner | Upload media. |
| DELETE | `/api/v1/posts/<id>/media/<media_id>/` | IsObjectOwner | Remove media. |

### `services/content_service.py` — Full functions required:

```python
def create_post(user, title, content_type, notes, tags) -> Post: ...
def update_post(post, **fields) -> Post: ...
def soft_delete_post(post) -> None: ...     # also cancels schedules
def transition_post_status(post, new_status) -> Post: ...    # uses can_transition_to()
def add_variant(post, platform_slug, content, metadata, ai_generated) -> PostVariant: ...
def update_variant(variant, content, metadata) -> PostVariant: ...
def upload_media(post, file, alt_text, order) -> PostMedia: ...
    # validate: image max 10MB, video max 100MB
    # validate: allowed types = jpg, png, gif, mp4, mov
    # extract dimensions using Pillow for images
    # calculate file_size_kb
def remove_media(media) -> None: ...

PLATFORM_CHAR_LIMITS = {
    'twitter': 280,
    'instagram': 2200,
    'linkedin': 3000,
    'facebook': 63206,
    'youtube': 5000,
    'tiktok': 2200,
}

def validate_variant_content(platform_slug, content) -> None: ...
    # raises ValidationError if content exceeds platform char limit
```

### Media Serializer validation rules:
- Allowed image MIME types: `image/jpeg`, `image/png`, `image/gif`, `image/webp`
- Allowed video MIME types: `video/mp4`, `video/quicktime`
- Max image size: 10 MB
- Max video size: 100 MB
- Max media per post: 10 files
- Use `Pillow` to verify images are not corrupted on upload

---

## Step 6 — Schedule Model + Celery Dispatch

**Files:**
- `apps/scheduler/models.py`
- `apps/scheduler/tasks.py`
- `apps/scheduler/beat_schedule.py`
- `apps/scheduler/serializers.py`
- `apps/scheduler/views.py`
- `apps/scheduler/urls.py`
- `services/schedule_service.py`

### Schedule Model

```python
class Schedule(BaseModel):
    """
    Represents when a specific PostVariant will be published
    via a specific PlatformAccount.
    """
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        DISPATCHED = 'dispatched', 'Dispatched'
        PUBLISHED = 'published', 'Published'
        FAILED = 'failed', 'Failed'
        CANCELLED = 'cancelled', 'Cancelled'
        RETRYING = 'retrying', 'Retrying'

    post_variant = models.ForeignKey('content.PostVariant', on_delete=models.CASCADE, related_name='schedules')
    platform_account = models.ForeignKey('accounts.PlatformAccount', on_delete=models.CASCADE, related_name='schedules')
    scheduled_at = models.DateTimeField(db_index=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    celery_task_id = models.CharField(max_length=255, blank=True)  # ETA task ID for cancellation
    retry_count = models.PositiveSmallIntegerField(default=0)
    max_retries = models.PositiveSmallIntegerField(default=3)
    published_at = models.DateTimeField(null=True, blank=True)
    failure_reason = models.TextField(blank=True)
    platform_post_id = models.CharField(max_length=255, blank=True)  # ID returned by platform after publish

    class Meta:
        verbose_name = 'Schedule'
        verbose_name_plural = 'Schedules'
        ordering = ['scheduled_at']
        indexes = [
            models.Index(fields=['status', 'scheduled_at']),
            models.Index(fields=['platform_account', 'scheduled_at']),
        ]

    def __str__(self):
        return f"{self.post_variant} at {self.scheduled_at} [{self.status}]"
```

### Celery Tasks (`apps/scheduler/tasks.py`)

```python
@shared_task(bind=True, max_retries=3, autoretry_for=(PlatformError,), default_retry_delay=300)
def dispatch_post(self, schedule_id: str) -> dict:
    """
    Main dispatch task. Called at scheduled_at time via ETA.

    Flow:
    1. Load Schedule by ID. If not found or status != PENDING, abort silently.
    2. Set status → DISPATCHED, save celery_task_id.
    3. Load PlatformAccount, check is_active, get valid token (auto-refresh).
    4. Load PostVariant content and media.
    5. Look up adapter from integrations.registry.
    6. Call adapter.publish_post(platform_account, post_variant).
    7. On success: set status=PUBLISHED, published_at=now(), platform_post_id.
       Also transition parent Post status to PUBLISHED if all variants published.
    8. On PlatformError: increment retry_count, set status=RETRYING, re-raise to trigger autoretry.
    9. On final failure (max retries exceeded): set status=FAILED, failure_reason=str(exc).
       Also transition parent Post to FAILED.
    10. Log every state change as structured JSON.
    """

@shared_task(bind=True)
def retry_failed_schedules(self) -> None:
    """
    Celery beat task: runs every 10 minutes.
    Finds Schedule records with status=FAILED and retry_count < max_retries and
    scheduled_at was in the past 24 hours.
    Re-enqueues them via dispatch_post.apply_async with a short delay.
    """

@shared_task(bind=True)
def cleanup_old_tasks(self) -> None:
    """
    Celery beat task: runs daily at 2am.
    Deletes django-celery-results records older than 30 days.
    """
```

### Celery Beat Schedule (`apps/scheduler/beat_schedule.py`)

```python
CELERY_BEAT_SCHEDULE = {
    'refresh-expired-tokens': {
        'task': 'apps.accounts.tasks.refresh_expired_tokens',
        'schedule': crontab(minute='*/30'),  # every 30 minutes
    },
    'retry-failed-schedules': {
        'task': 'apps.scheduler.tasks.retry_failed_schedules',
        'schedule': crontab(minute='*/10'),  # every 10 minutes
    },
    'cleanup-old-tasks': {
        'task': 'apps.scheduler.tasks.cleanup_old_tasks',
        'schedule': crontab(hour=2, minute=0),  # daily 2am
    },
}
```

### Schedule Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/v1/schedules/` | List schedules. Filter by status, platform, date range. |
| POST | `/api/v1/schedules/` | Create schedule. Validates scheduled_at is future. Enqueues Celery ETA task. |
| GET | `/api/v1/schedules/<id>/` | Retrieve schedule with status. |
| DELETE | `/api/v1/schedules/<id>/` | Cancel pending schedule. Revokes Celery task. |
| POST | `/api/v1/schedules/<id>/retry/` | Manually retry a failed schedule immediately. |
| GET | `/api/v1/schedules/calendar/` | Returns schedules grouped by date for calendar view. Query params: start, end (ISO dates). |

### `services/schedule_service.py` — Full functions required:

```python
def create_schedule(post_variant, platform_account, scheduled_at) -> Schedule:
    """Validate, create Schedule record, enqueue dispatch_post.apply_async(eta=scheduled_at)."""

def cancel_schedule(schedule) -> None:
    """Set status=CANCELLED. Revoke Celery task using celery_task_id."""

def retry_schedule_now(schedule) -> Schedule:
    """Validate status=FAILED. Reset retry_count, re-enqueue immediately."""

def get_calendar_view(user, start_date, end_date) -> dict:
    """Return schedules grouped by date string for frontend calendar."""
```

---

## Step 7 — Platform Adapter Interface + Twitter

**Files:**
- `integrations/base.py`
- `integrations/twitter.py`
- `integrations/instagram.py`
- `integrations/linkedin.py`
- `integrations/registry.py`

### `integrations/base.py` — Abstract Adapter

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class PublishResult:
    success: bool
    platform_post_id: str
    url: str = ''
    raw_response: dict = None

@dataclass
class AccountMetrics:
    followers: int
    following: int
    posts_count: int
    avg_engagement_rate: float
    raw_response: dict = None

class BasePlatformAdapter(ABC):
    """
    All platform adapters must implement this interface.
    Adapters are stateless — platform_account is always passed as argument.
    """

    @abstractmethod
    def publish_post(self, platform_account, post_variant) -> PublishResult:
        """
        Publish a PostVariant to the platform.
        Must raise PlatformError on any failure (rate limit, API error, auth error).
        Must NOT raise on success.
        """

    @abstractmethod
    def delete_post(self, platform_account, platform_post_id: str) -> bool:
        """Delete a published post. Returns True on success."""

    @abstractmethod
    def fetch_account_metrics(self, platform_account) -> AccountMetrics:
        """Fetch current metrics for the connected account."""

    @abstractmethod
    def refresh_token(self, platform_account):
        """
        Refresh the OAuth token.
        Must update platform_account._access_token (encrypted) and token_expires_at.
        Must save the updated platform_account.
        Returns updated platform_account.
        """

    @abstractmethod
    def validate_content(self, post_variant) -> list[str]:
        """
        Validate content against platform rules.
        Returns list of error strings (empty = valid).
        """
```

### `integrations/twitter.py` — Full Implementation

```python
class TwitterAdapter(BasePlatformAdapter):
    """
    Twitter/X v2 API adapter using tweepy.
    Supports: text posts, image posts.
    Rate limits: 50 posts per 24 hours per account.
    """

    def _get_client(self, platform_account) -> tweepy.Client:
        token = platform_account.access_token  # auto-decrypts
        return tweepy.Client(access_token=token, ...)

    def publish_post(self, platform_account, post_variant) -> PublishResult:
        """
        - Get tweepy client
        - If post has media: upload each media file first using tweepy API v1.1 media upload
        - Create tweet with text and media_ids
        - Return PublishResult with tweet id and URL
        - Wrap all tweepy exceptions in PlatformError
        """

    def delete_post(self, platform_account, platform_post_id: str) -> bool:
        """Delete tweet by ID."""

    def fetch_account_metrics(self, platform_account) -> AccountMetrics:
        """Use GET /2/users/:id with user.fields=public_metrics."""

    def refresh_token(self, platform_account):
        """Twitter OAuth2 PKCE token refresh using requests."""

    def validate_content(self, post_variant) -> list[str]:
        errors = []
        if len(post_variant.content) > 280:
            errors.append(f"Content exceeds Twitter 280 character limit ({len(post_variant.content)} chars)")
        return errors
```

### `integrations/registry.py`

```python
from integrations.twitter import TwitterAdapter
from integrations.instagram import InstagramAdapter
from integrations.linkedin import LinkedInAdapter

ADAPTER_REGISTRY: dict[str, type[BasePlatformAdapter]] = {
    'twitter': TwitterAdapter,
    'instagram': InstagramAdapter,
    'linkedin': LinkedInAdapter,
}

def get_adapter(platform_slug: str) -> BasePlatformAdapter:
    """
    Instantiate and return the correct adapter for a platform slug.
    Raises ValueError for unknown slugs.
    """
    cls = ADAPTER_REGISTRY.get(platform_slug)
    if not cls:
        raise ValueError(f"No adapter registered for platform: {platform_slug}")
    return cls()
```

### Instagram and LinkedIn adapters: produce skeleton with `raise NotImplementedError("Phase 2")` in every method. Do not skip the class or methods.

---

## Step 8 — Security Middleware + Audit Log

**Files:**
- `core/middleware.py` (complete)
- Axes + Ratelimit wiring in settings
- Auditlog registration on models

### `core/middleware.py`

```python
class RequestLoggingMiddleware:
    """
    Logs every request as structured JSON:
    {
        "ts": "ISO8601",
        "method": "POST",
        "path": "/api/v1/posts/",
        "user_id": "uuid or null",
        "status": 200,
        "duration_ms": 42,
        "ip": "1.2.3.4",
        "user_agent": "...",
        "request_id": "uuid"  # injected into request and response header X-Request-ID
    }
    Never log request body. Do not log /health/ or /admin/jsi18n/.
    """

class SecurityHeadersMiddleware:
    """
    Injects security headers on every response:
    - Content-Security-Policy: default-src 'self'; img-src 'self' data: blob:; script-src 'self'; style-src 'self' 'unsafe-inline'
    - X-Content-Type-Options: nosniff
    - X-Frame-Options: DENY
    - Referrer-Policy: strict-origin-when-cross-origin
    - Permissions-Policy: camera=(), microphone=(), geolocation=()
    """
```

### Auditlog — Register these models:

```python
# In each app's apps.py ready() method:
auditlog.register(User, exclude_fields=['password', 'email_verification_token'])
auditlog.register(PlatformAccount, exclude_fields=['_access_token', '_refresh_token'])
auditlog.register(Post)
auditlog.register(Schedule)
```

### Django-axes config (add to `base.py`):

```python
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=30)
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_CALLABLE = 'core.exceptions.axes_lockout_response'
AXES_HANDLER = 'axes.handlers.database.AxesDatabaseHandler'
AXES_ENABLE_ADMIN = True
AXES_LOCKOUT_PARAMETERS = [['username', 'ip_address']]
```

### Django-ratelimit — Apply to views:

```python
# Auth endpoints:
@method_decorator(ratelimit(key='ip', rate='10/m', method='POST', block=True), name='dispatch')
class RegisterView(APIView): ...

@method_decorator(ratelimit(key='ip', rate='10/m', method='POST', block=True), name='dispatch')
class LoginView(APIView): ...

# General API: handled by DRF throttling in settings
```

---

## Step 9 — Docker Compose + Local Dev Setup

**Files:**
- `Dockerfile`
- `docker-compose.yml`
- `Makefile`

### `Dockerfile`

```dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

COPY requirements/base.txt requirements/base.txt
COPY requirements/development.txt requirements/development.txt
RUN pip install --no-cache-dir -r requirements/development.txt

COPY . .

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
```

### `docker-compose.yml`

```yaml
version: '3.9'

services:
  db:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: rootpassword
      MYSQL_DATABASE: socialos_db
      MYSQL_USER: socialos
      MYSQL_PASSWORD: password
    volumes:
      - mysql_data:/var/lib/mysql
    ports:
      - "3306:3306"
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      retries: 5

  web:
    build: .
    command: python manage.py runserver 0.0.0.0:8000
    volumes:
      - .:/app
      - media_files:/app/media
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy

  celery_worker:
    build: .
    command: celery -A config worker -l info -Q default,high_priority -c 4
    volumes:
      - .:/app
    env_file:
      - .env
    depends_on:
      - db
      - redis

  celery_beat:
    build: .
    command: celery -A config beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
    volumes:
      - .:/app
    env_file:
      - .env
    depends_on:
      - db
      - redis

volumes:
  mysql_data:
  media_files:
```

### `Makefile`

```makefile
.PHONY: up down shell migrate seed test lint

up:
	docker-compose up -d

down:
	docker-compose down

shell:
	docker-compose exec web python manage.py shell_plus

migrate:
	docker-compose exec web python manage.py makemigrations
	docker-compose exec web python manage.py migrate

seed:
	docker-compose exec web python manage.py loaddata platforms

test:
	docker-compose exec web pytest --cov=. --cov-report=term-missing -v

lint:
	docker-compose exec web black .
	docker-compose exec web flake8 .

createsuperuser:
	docker-compose exec web python manage.py createsuperuser

celery-logs:
	docker-compose logs -f celery_worker

beat-logs:
	docker-compose logs -f celery_beat
```

---

## Tests (`tests/conftest.py`)

```python
# Provide these pytest fixtures (all others in app-level conftest):

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def user(db):
    """Verified, active user."""
    return UserFactory(is_verified=True)

@pytest.fixture
def auth_client(api_client, user):
    """API client authenticated as verified user."""
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')
    return api_client

@pytest.fixture
def platform_twitter(db):
    return Platform.objects.get_or_create(slug='twitter', defaults={'name': 'Twitter / X', 'is_active': True})[0]

@pytest.fixture
def platform_account(db, user, platform_twitter):
    return PlatformAccountFactory(user=user, platform=platform_twitter)

@pytest.fixture
def post(db, user):
    return PostFactory(user=user, status='draft')

# Use factory-boy to produce UserFactory, PlatformAccountFactory, PostFactory, etc.
```

---

## Analytics App — Schema Only (Phase 1)

**File:** `apps/analytics/models.py`

```python
class PostMetricSnapshot(BaseModel):
    """
    Point-in-time metric snapshot for a published post on a specific platform.
    Data is pulled by a Celery task (Phase 2).
    """
    schedule = models.ForeignKey('scheduler.Schedule', on_delete=models.CASCADE, related_name='metric_snapshots')
    captured_at = models.DateTimeField(auto_now_add=True, db_index=True)
    impressions = models.PositiveIntegerField(default=0)
    reach = models.PositiveIntegerField(default=0)
    likes = models.PositiveIntegerField(default=0)
    comments = models.PositiveIntegerField(default=0)
    shares = models.PositiveIntegerField(default=0)
    clicks = models.PositiveIntegerField(default=0)
    saves = models.PositiveIntegerField(default=0)
    engagement_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    raw_response = models.JSONField(default=dict)

    class Meta:
        verbose_name = 'Post Metric Snapshot'
        verbose_name_plural = 'Post Metric Snapshots'
        ordering = ['-captured_at']
        indexes = [
            models.Index(fields=['schedule', 'captured_at']),
        ]
```

---

## Phase 1 Completion Checklist

Before moving to Phase 2, verify all of these pass:

- [ ] `docker-compose up` starts all 5 services with no errors
- [ ] `make migrate` runs all migrations with no warnings
- [ ] `make test` passes with ≥80% coverage
- [ ] `/api/v1/auth/register/` creates user, sends verification email (console)
- [ ] `/api/v1/auth/login/` returns JWT pair
- [ ] 5 failed logins lock the account for 30 minutes
- [ ] `/api/v1/platforms/connect/` returns OAuth URL for Twitter
- [ ] Tokens stored in DB are Fernet-encrypted (verify in MySQL shell: `SELECT access_token FROM accounts_platformaccount LIMIT 1;` — must be unreadable ciphertext)
- [ ] Creating a Post, adding a Twitter variant, and scheduling it enqueues a Celery task (check flower or `celery_taskmeta`)
- [ ] Cancelling a schedule revokes the Celery task
- [ ] `dispatch_post` task calls `TwitterAdapter.publish_post()` and updates schedule status
- [ ] Failed tasks retry with exponential backoff up to max_retries
- [ ] All API endpoints return 401 without a valid JWT
- [ ] Response headers include `X-Content-Type-Options`, `X-Frame-Options`
- [ ] Auditlog records changes to Post and Schedule models

---

## What Comes Next (Phase 2 — AI Agent Layer)

Once Phase 1 checklist is fully green:

- **Content generation agent** (Claude API + LangChain) — generates PostVariants from a brief
- **Optimal timing agent** — analyses past schedule performance to suggest best posting times
- **Trend detector** — pulls trending hashtags and topics per platform
- **Analytics pull jobs** — populates `PostMetricSnapshot` via Celery beat
- **Insights agent** — weekly digest of performance, suggestions, growth blockers
- **ChromaDB** — embed published posts for style reference and deduplication
- **Instagram + LinkedIn adapters** — complete the platform adapter implementations