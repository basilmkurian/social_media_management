from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


class PlatformError(Exception):
    """Raised when a platform API call fails."""


class TokenExpiredError(Exception):
    """Raised when an OAuth token has expired."""


class TokenRefreshError(Exception):
    """Raised when token refresh fails."""


class ScheduleConflictError(Exception):
    """Raised when a schedule conflict is detected."""


def custom_exception_handler(exc, context):
    """Custom DRF exception handler."""
    if isinstance(exc, PlatformError):
        return Response({'detail': str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
    if isinstance(exc, TokenExpiredError):
        return Response({'detail': str(exc)}, status=status.HTTP_401_UNAUTHORIZED)
    if isinstance(exc, TokenRefreshError):
        return Response({'detail': str(exc)}, status=status.HTTP_401_UNAUTHORIZED)
    if isinstance(exc, ScheduleConflictError):
        return Response({'detail': str(exc)}, status=status.HTTP_409_CONFLICT)

    response = exception_handler(exc, context)
    return response


def axes_lockout_response(request, credentials, *args, **kwargs):
    """Custom Axes lockout response."""
    from django.http import JsonResponse

    return JsonResponse(
        {'detail': 'Account locked due to too many failed login attempts. Try again in 30 minutes.'},
        status=403,
    )
