from django.apps import AppConfig


class ContentConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.content'
    label = 'content'
    verbose_name = 'Content'

    def ready(self):
        from auditlog.registry import auditlog

        from apps.content.models import Post

        auditlog.register(Post)
