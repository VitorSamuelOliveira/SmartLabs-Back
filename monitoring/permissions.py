from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import User


class IsAdminOrReadOnly(BasePermission):
    """
    Authenticated users may read. Writing requires a superuser or an account
    with the administrator role.
    """

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False

        if request.method in SAFE_METHODS or user.is_superuser:
            return True

        return getattr(user, "role", None) == User.Role.ADMIN
