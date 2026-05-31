from django.utils.decorators import method_decorator
from django_ratelimit.decorators import ratelimit
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.serializers import (
    ChangePasswordSerializer,
    ConnectPlatformSerializer,
    LoginSerializer,
    OAuthCallbackSerializer,
    PlatformAccountSerializer,
    PlatformSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    VerifyEmailSerializer,
)
from core.permissions import IsVerifiedUser
from services import account_service


@method_decorator(ratelimit(key='ip', rate='10/m', method='POST', block=True), name='dispatch')
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = account_service.register_user(
            email=serializer.validated_data['email'],
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password'],
        )
        return Response(UserProfileSerializer(user).data, status=status.HTTP_201_CREATED)


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = account_service.verify_email(str(serializer.validated_data['token']))
        return Response(UserProfileSerializer(user).data)


@method_decorator(ratelimit(key='ip', rate='10/m', method='POST', block=True), name='dispatch')
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from core.middleware import RequestLoggingMiddleware

        from axes.handlers.proxy import AxesProxyHandler

        email = serializer.validated_data['email']
        credentials = {'username': email}

        try:
            user = account_service.authenticate_user(
                email=email,
                password=serializer.validated_data['password'],
                request=request,
                ip_address=RequestLoggingMiddleware._get_client_ip(request),
            )
        except ValueError as exc:
            if AxesProxyHandler.is_locked(request, credentials):
                from core.exceptions import axes_lockout_response
                return axes_lockout_response(request, credentials)
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if not user.is_verified:
            return Response({'detail': 'Email verification required.'}, status=status.HTTP_403_FORBIDDEN)

        refresh = RefreshToken.for_user(user)
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserProfileSerializer(user).data,
        })


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if refresh_token:
            token = RefreshToken(refresh_token)
            token.blacklist()
        return Response({'detail': 'Successfully logged out.'})


class MeView(APIView):
    permission_classes = [IsAuthenticated, IsVerifiedUser]

    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)

    def patch(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = account_service.update_user_profile(request.user, **serializer.validated_data)
        return Response(UserProfileSerializer(user).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            account_service.change_password(
                request.user,
                serializer.validated_data['old_password'],
                serializer.validated_data['new_password'],
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'detail': 'Password changed successfully.'})


class PlatformListView(APIView):
    permission_classes = [IsAuthenticated, IsVerifiedUser]

    def get(self, request):
        from apps.accounts.models import Platform
        platforms = Platform.objects.filter(is_active=True)
        return Response(PlatformSerializer(platforms, many=True).data)


class ConnectedAccountsView(APIView):
    permission_classes = [IsAuthenticated, IsVerifiedUser]

    def get(self, request):
        accounts = account_service.get_connected_accounts(request.user)
        return Response(PlatformAccountSerializer(accounts, many=True).data)


class ConnectPlatformView(APIView):
    permission_classes = [IsAuthenticated, IsVerifiedUser]

    def post(self, request):
        serializer = ConnectPlatformSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = account_service.initiate_oauth(request.user, serializer.validated_data['platform_slug'])
        except Exception as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result)


class OAuthCallbackView(APIView):
    permission_classes = [IsAuthenticated, IsVerifiedUser]

    def post(self, request):
        serializer = OAuthCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            account = account_service.handle_oauth_callback(**serializer.validated_data)
        except Exception as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(PlatformAccountSerializer(account).data, status=status.HTTP_201_CREATED)


class DisconnectPlatformView(APIView):
    permission_classes = [IsAuthenticated, IsVerifiedUser]

    def delete(self, request, account_id):
        try:
            account_service.disconnect_platform_account(request.user, account_id)
        except Exception as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PlatformAccountStatusView(APIView):
    permission_classes = [IsAuthenticated, IsVerifiedUser]

    def get(self, request, account_id):
        from apps.accounts.models import PlatformAccount
        try:
            account = PlatformAccount.objects.get(id=account_id, user=request.user)
        except PlatformAccount.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(account_service.get_account_status(account))


class TokenRefreshViewCustom(TokenRefreshView):
    permission_classes = [AllowAny]
