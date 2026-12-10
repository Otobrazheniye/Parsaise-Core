from rest_framework.permissions import BasePermission


class IsApprovedUser(BasePermission):
    message = "Account is not approved."

    def has_permission(self, request, view):
        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.status == user.Status.ACTIVE
        )
