import re

from django.contrib.auth import get_user_model
from rest_framework import serializers

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    username = serializers.CharField(max_length=50)
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value

    def validate_password(self, value):
        if not re.search(r'[A-Z]', value):
            raise serializers.ValidationError('Password must contain at least one uppercase letter.')
        if not re.search(r'\d', value):
            raise serializers.ValidationError('Password must contain at least one digit.')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', value):
            raise serializers.ValidationError('Password must contain at least one special character.')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'display_name', 'is_verified', 'created_at']
        read_only_fields = ['id', 'email', 'is_verified', 'created_at']


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        if not re.search(r'[A-Z]', value):
            raise serializers.ValidationError('Password must contain at least one uppercase letter.')
        if not re.search(r'\d', value):
            raise serializers.ValidationError('Password must contain at least one digit.')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', value):
            raise serializers.ValidationError('Password must contain at least one special character.')
        return value

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': 'Passwords do not match.'})
        return attrs


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.UUIDField()


class PlatformSerializer(serializers.ModelSerializer):
    class Meta:
        model = None
        fields = ['id', 'name', 'slug', 'is_active', 'icon_url']

    def __init__(self, *args, **kwargs):
        from apps.accounts.models import Platform
        self.Meta.model = Platform
        super().__init__(*args, **kwargs)


class PlatformAccountSerializer(serializers.ModelSerializer):
    platform = serializers.StringRelatedField()

    class Meta:
        model = None
        fields = [
            'id', 'platform', 'account_handle', 'account_id',
            'token_expires_at', 'scopes_granted', 'account_metadata',
            'is_active', 'connected_at', 'last_used_at',
        ]
        read_only_fields = fields

    def __init__(self, *args, **kwargs):
        from apps.accounts.models import PlatformAccount
        self.Meta.model = PlatformAccount
        super().__init__(*args, **kwargs)


class ConnectPlatformSerializer(serializers.Serializer):
    platform_slug = serializers.CharField(max_length=20)


class OAuthCallbackSerializer(serializers.Serializer):
    state = serializers.CharField()
    code = serializers.CharField()
    access_token = serializers.CharField(required=False)
    refresh_token = serializers.CharField(required=False, allow_blank=True)
    account_handle = serializers.CharField(required=False)
    account_id = serializers.CharField(required=False)
