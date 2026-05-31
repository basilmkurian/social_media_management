"""
Root URL configuration — all API routes versioned under /api/v1/.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('apps.accounts.urls.auth')),
    path('api/v1/platforms/', include('apps.accounts.urls.platforms')),
    path('api/v1/posts/', include('apps.content.urls')),
    path('api/v1/schedules/', include('apps.scheduler.urls')),
    path('health/', include('core.urls')),
]
