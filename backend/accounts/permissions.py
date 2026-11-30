from rest_framework.permissions import BasePermission

from accounts.models import User


def _role(user):
    return getattr(user, "role", None)


class IsAdministrator(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and _role(request.user) == User.Role.ADMINISTRATOR)


class IsAdminOrCoordinator(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and _role(request.user) in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}
        )


class IsSupervisorOrAdministrator(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and _role(request.user) in {User.Role.SUPERVISOR, User.Role.ADMINISTRATOR}
        )
