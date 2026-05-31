from django.urls import path

from apps.accounts.views import (
    ConnectPlatformView,
    ConnectedAccountsView,
    DisconnectPlatformView,
    OAuthCallbackView,
    PlatformAccountStatusView,
    PlatformListView,
)

urlpatterns = [
    path('', PlatformListView.as_view(), name='platform-list'),
    path('connected/', ConnectedAccountsView.as_view(), name='platform-connected'),
    path('connect/', ConnectPlatformView.as_view(), name='platform-connect'),
    path('callback/', OAuthCallbackView.as_view(), name='platform-callback'),
    path('disconnect/<uuid:account_id>/', DisconnectPlatformView.as_view(), name='platform-disconnect'),
    path('<uuid:account_id>/status/', PlatformAccountStatusView.as_view(), name='platform-status'),
]
