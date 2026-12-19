from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

from .session_cookies import REFRESH_COOKIE_NAME

User = get_user_model()


class AuthenticationAPITests(APITestCase):

    def setUp(self):
        self.register_url = reverse("user-register")
        self.login_url = reverse("user-login")
        self.me_url = reverse("user-me")

        self.logout_url = reverse("user-logout")
        self.refresh_url = reverse("token_refresh")
        self.refresh_url = reverse("user-refresh")
        self.logout_url = reverse("user-logout")


    def test_registration_creates_pending_user(self):
        data = {
            "email": "new@example.com",
            "password": "StrongPassword123!",
            "full_name": "Test User",
            "company": "Paradise Core 89",}

        response = self.client.post(
            self.register_url,
            data,
            format="json",)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,)

        user = User.objects.get(email=data["email"])

        self.assertEqual(user.status, User.Status.PENDING)
        self.assertTrue(user.check_password(data["password"]))

        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)


    def test_pending_user_cannot_login(self):
        User.objects.create_user(
            email="pending@example.com",
            password="StrongPassword123!",)

        response = self.client.post(
            self.login_url,
            {
                "email": "pending@example.com",
                "password": "StrongPassword123!",
            },
            format="json",)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST,)

        self.assertNotIn("access", response.data)


    def test_active_user_can_login_and_access_profile(self):
        user = User.objects.create_user(
            email="active@example.com",
            password="StrongPassword123!",
            status=User.Status.ACTIVE,)

        response = self.client.post(
            self.login_url,
            {
                "email": user.email,
                "password": "StrongPassword123!",
            },
            format="json",)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,)

        access_token = response.data["access"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access_token}")

        profile_response = self.client.get(self.me_url)

        self.assertEqual(
            profile_response.status_code,
            status.HTTP_200_OK,)

        self.assertEqual(
            profile_response.data["email"],
            user.email,)


    def test_revoked_approval_blocks_jwt(self):
        user = User.objects.create_user(
            email="revoked@example.com",
            password="StrongPassword123!",
            status=User.Status.ACTIVE,)

        login_response = self.client.post(
            self.login_url,
            {"email": user.email,"password": "StrongPassword123!",},format="json",)

        self.assertEqual(login_response.status_code, 200)

        access = login_response.data["access"]
        refresh = response.cookies[REFRESH_COOKIE_NAME].value


        # Administrator revokes approval
        user.status = User.Status.PENDING
        user.save(update_fields=["status"])


        # Old Access Token must not work
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        response = self.client.get(self.me_url)

        self.assertEqual(response.status_code, 401)


        # Old Refresh Token must not issue new Access
        self.client.credentials()

        response = self.client.post(
        reverse("token_refresh"),
        {"refresh": refresh},
        format="json",)

        self.assertEqual(response.status_code, 401)


    def login_active_user(self, email):
        password = "StrongPassword123!"

        user = User.objects.create_user(
            email=email,
            password=password,
            status=User.Status.ACTIVE,)

        response = self.client.post(
            self.login_url,
            {"email": email, "password": password,},format="json",)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,)

        return (
            user,
            response.data["access"],
            response.data["refresh"],)


        
    def test_logout_blacklists_refresh_token(self):
        user, access, refresh = self.login_active_user(
            "logout@example.com")

        token_jti = RefreshToken(refresh)["jti"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access}")

        response = self.client.post(
            self.logout_url,
            {"refresh": refresh},
            format="json",)

        self.assertEqual(response.status_code, status.HTTP_200_OK,)

        self.assertTrue(
            BlacklistedToken.objects.filter(
                token__jti=token_jti
            ).exists()
        )


    def test_blacklisted_refresh_cannot_be_reused(self):
        user, access, refresh = self.login_active_user(
            "reuse@example.com")

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access}")

        logout_response = self.client.post(
            self.logout_url,
            {"refresh": refresh},
            format="json",)

        self.assertEqual(logout_response.status_code, status.HTTP_200_OK,)

        self.client.credentials()

        refresh_response = self.client.post(
            self.refresh_url,
            {"refresh": refresh},
            format="json",)

        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED,)

        self.assertNotIn("access", refresh_response.data)


    def test_user_cannot_logout_another_users_refresh(self):
        user_a, access_a, refresh_a = self.login_active_user(
            "user-a@example.com")

        user_b, access_b, refresh_b = self.login_active_user(
            "user-b@example.com")

        # User A tries to revoke User B's refresh token.
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access_a}")

        response = self.client.post(
            self.logout_url,
            {"refresh": refresh_b},
            format="json",)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,)

        # User B's refresh token must remain valid.
        self.client.credentials()

        refresh_response = self.client.post(
            self.refresh_url,
            {"refresh": refresh_b},
            format="json",)

        self.assertEqual(
            refresh_response.status_code,
            status.HTTP_200_OK,)

        self.assertIn("access", refresh_response.data)


#CSRF

    def test_cookie_auth_requires_csrf(self):
        client = APIClient(enforce_csrf_checks=True)

        user = User.objects.create_user(
            email="csrf@example.com",
            password="StrongPassword123!",
            status=User.Status.ACTIVE,)

        credentials = {
            "email": user.email,
            "password": "StrongPassword123!",}

        # Login without CSRF must fail.
        response = client.post(
            self.login_url,
            credentials,
            format="json",)
        self.assertEqual(response.status_code, 403)

        # Initialize CSRF cookie.
        client.get(reverse("csrf_cookie"))
        csrf = client.cookies["csrftoken"].value

        # Login with CSRF succeeds.
        response = client.post(
            self.login_url,
            credentials,
            format="json",
            HTTP_X_CSRFTOKEN=csrf,)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("refresh", response.data)

        cookie = response.cookies[REFRESH_COOKIE_NAME]
        self.assertTrue(cookie["httponly"])

        # Refresh without CSRF must fail.
        response = client.post(
            self.refresh_url, {}, format="json")
        self.assertEqual(response.status_code, 403)

        # Refresh with CSRF succeeds.
        response = client.post(
            self.refresh_url,
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,)
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)

        # Logout without CSRF must fail.
        response = client.post(
            self.logout_url, {}, format="json")
        self.assertEqual(response.status_code, 403)

        # Logout with CSRF succeeds.
        response = client.post(
            self.logout_url,
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf,)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.cookies[REFRESH_COOKIE_NAME]["max-age"],0)

