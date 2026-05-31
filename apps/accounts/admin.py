from django.contrib import admin

from apps.accounts.models import Platform, PlatformAccount, User

admin.site.register(User)
admin.site.register(Platform)
admin.site.register(PlatformAccount)
