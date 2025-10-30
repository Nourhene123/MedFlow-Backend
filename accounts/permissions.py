# accounts/permissions.py
from rest_framework import permissions
from .models import PermissionEnum

class IsAdminUserType(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and request.user.user_type == 'ADMIN'
        )
    
class IsManagerUserType(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user and request.user.is_authenticated and request.user.user_type == 'MANAGER'
        )
    
class HasEnumPermission(permissions.BasePermission):
    """
    DRF permission that checks if the user has the permission code set by the view.
    The view should set `required_permission` (string equal to PermissionEnum.value)
    or implement get_required_permission(self) to return it dynamically.
    """

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        if getattr(user, 'is_superuser', False) or user.user_type == 'MANAGER':
            return True

        required = getattr(view, 'required_permission', None)
        if callable(required):
            required = required()

        if not required:
            return True

        return user.has_permission_code(required)