from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.accounts'
    label = 'accounts'
    verbose_name = 'Accounts'

    def ready(self):
        from auditlog.registry import auditlog

        from apps.accounts.models import PlatformAccount, User

        auditlog.register(User, exclude_fields=['password', 'email_verification_token'])
        auditlog.register(PlatformAccount, exclude_fields=['_access_token', '_refresh_token'])
