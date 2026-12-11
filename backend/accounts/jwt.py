from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed


def is_approved_user(user):
    return bool(
        user is not None
        and user.is_active
        and user.status == user.Status.ACTIVE
    )


class ApprovedJWTAuthentication(JWTAuthentication):

    def get_user(self, validated_token):
        user = super().get_user(validated_token)

        if not is_approved_user(user):
            raise AuthenticationFailed(
                "Account is not approved.",
                code="account_not_approved",
            )

        return user
