
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase, APIClient

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
)

from .session_cookies import REFRESH_COOKIE_NAME


User = get_user_model()


class AuthenticationAPITests(APITestCase):

    def setUp(self):
        self.register_url = reverse("user-register")
        self.login_url = reverse("user-login")
        self.me_url = reverse("user-me")
        self.logout_url = reverse("user-logout")
        self.refresh_url = reverse("user-refresh")
        self.csrf_url = reverse("csrf_cookie")

    # Helper: create an ACTIVE user and log in.
    def login_active_user(self, email, client=None):
        if client is None:
            client = self.client

        password = "StrongPassword123!"

        user = User.objects.create_user(
            email=email,
            password=password,
            status=User.Status.ACTIVE,
        )

        response = client.post(
            self.login_url,
            {
                "email": email,
                "password": password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertNotIn("refresh", response.data)

        refresh_cookie = response.cookies[REFRESH_COOKIE_NAME]

        self.assertTrue(refresh_cookie["httponly"])

        return (
            user,
            response.data["access"],
            refresh_cookie.value,
        )

    # 1. Registration
    def test_registration_creates_pending_user(self):
        data = {
            "email": "new@example.com",
            "password": "StrongPassword123!",
            "full_name": "Test User",
            "company": "Paradise Core 89",
        }

        response = self.client.post(
            self.register_url,
            data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(email=data["email"])

        self.assertEqual(user.status, User.Status.PENDING)
        self.assertTrue(user.check_password(data["password"]))

        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    # 2. PENDING cannot log in
    def test_pending_user_cannot_login(self):
        User.objects.create_user(
            email="pending@example.com",
            password="StrongPassword123!",
        )

        response = self.client.post(
            self.login_url,
            {
                "email": "pending@example.com",
                "password": "StrongPassword123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertNotIn("access", response.data)
        self.assertNotIn(REFRESH_COOKIE_NAME, response.cookies)

    # 3. ACTIVE can log in and access profile
    def test_active_user_can_login_and_access_profile(self):
        user, access, refresh = self.login_active_user(
            "active@example.com"
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access}"
        )

        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], user.email)

    # 4. Revoking ACTIVE blocks old tokens
    def test_revoked_approval_blocks_jwt(self):
        user, access, refresh = self.login_active_user(
            "revoked@example.com"
        )

        user.status = User.Status.PENDING
        user.save(update_fields=["status"])

        # Old Access must not work.
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access}"
        )

        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, 401)

        # Refresh is already stored in the client's cookie.
        self.client.credentials()

        response = self.client.post(
            self.refresh_url,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 401)
        self.assertNotIn("access", response.data)

    # 5. Logout blacklists Refresh
    def test_logout_blacklists_refresh_token(self):
        user, access, refresh = self.login_active_user(
            "logout@example.com"
        )

        token_jti = RefreshToken(refresh)["jti"]

        response = self.client.post(
            self.logout_url,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            BlacklistedToken.objects.filter(
                token__jti=token_jti
            ).exists()
        )

        self.assertEqual(
            response.cookies[REFRESH_COOKIE_NAME]["max-age"],
            0,
        )

    # 6. Blacklisted Refresh cannot be reused
    def test_blacklisted_refresh_cannot_be_reused(self):
        user, access, refresh = self.login_active_user(
            "reuse@example.com"
        )

        logout_response = self.client.post(
            self.logout_url,
            {},
            format="json",
        )

        self.assertEqual(logout_response.status_code, 200)

        # Simulate somebody trying to reuse the old token.
        self.client.cookies[REFRESH_COOKIE_NAME] = refresh

        refresh_response = self.client.post(
            self.refresh_url,
            {},
            format="json",
        )

        self.assertEqual(refresh_response.status_code, 401)
        self.assertNotIn("access", refresh_response.data)

    # 7. JSON body cannot revoke another user's Refresh
    def test_logout_ignores_refresh_token_in_body(self):
        user_a, access_a, refresh_a = self.login_active_user(
            "user-a@example.com"
        )

        # Separate browser/session for User B.
        client_b = APIClient()

        user_b, access_b, refresh_b = self.login_active_user(
            "user-b@example.com",
            client=client_b,
        )

        jti_a = RefreshToken(refresh_a)["jti"]
        jti_b = RefreshToken(refresh_b)["jti"]

        # User A sends User B's token inside JSON.
        response = self.client.post(
            self.logout_url,
            {"refresh": refresh_b},
            format="json",
        )

        # Logout ignores JSON and revokes A's cookie.
        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            BlacklistedToken.objects.filter(
                token__jti=jti_a
            ).exists()
        )

        self.assertFalse(
            BlacklistedToken.objects.filter(
                token__jti=jti_b
            ).exists()
        )

        # User B can still refresh their Access.
        refresh_response = client_b.post(
            self.refresh_url,
            {},
            format="json",
        )

        self.assertEqual(refresh_response.status_code, 200)
        self.assertIn("access", refresh_response.data)

    # 8. CSRF is required for cookie auth operations
    def test_cookie_auth_requires_csrf(self):
        client = APIClient(enforce_csrf_checks=True)

        user = User.objects.create_user(
            email="csrf@example.com",
            password="StrongPassword123!",
            status=User.Status.ACTIVE,
        )

        credentials = {
            "email": user.email,
            "password": "StrongPassword123!",
        }

        # Login without CSRF fails.
        response = client.post(
            self.login_url,
            credentials,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        # Initialize CSRF cookie.
        response = client.get(self.csrf_url)

        self.assertEqual(response.status_code, 200)

        csrf = client.cookies["csrftoken"].value

        # Login with CSRF succeeds.
        response = client.post(
            self.login_url,
            credentials,
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("refresh", response.data)

        cookie = response.cookies[REFRESH_COOKIE_NAME]
        self.assertTrue(cookie["httponly"])

        # Refresh without CSRF fails.
        response = client.post(
            self.refresh_url,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        # Refresh with CSRF succeeds.
        response = client.post(
            self.refresh_url,
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)

        # Logout without CSRF fails.
        response = client.post(
            self.logout_url,
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        # Logout with CSRF succeeds.
        response = client.post(
            self.logout_url,
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.cookies[REFRESH_COOKIE_NAME]["max-age"],
            0,
        )
