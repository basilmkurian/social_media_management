from django.apps import AppConfig


class SchedulerConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.scheduler'
    label = 'scheduler'
    verbose_name = 'Scheduler'

    def ready(self):
        from auditlog.registry import auditlog

        from apps.scheduler.models import Schedule

        auditlog.register(Schedule)
