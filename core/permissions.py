from rest_framework.permissions import BasePermission


class IsVerifiedUser(BasePermission):
    """Allows access only to verified users."""

    message = 'Email verification required.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.is_verified
        )


class IsObjectOwner(BasePermission):
    """Allows access only to the owner of the object."""

    def has_object_permission(self, request, view, obj):
        if hasattr(obj, 'user'):
            return obj.user == request.user
        return False
