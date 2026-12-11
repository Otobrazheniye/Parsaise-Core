from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


User = get_user_model()


class AuthenticationAPITests(APITestCase):

    def setUp(self):
        self.register_url = reverse("user-register")
        self.login_url = reverse("user-login")
        self.me_url = reverse("user-me")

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
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,)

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
            format="json",
        )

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
            status=User.Status.ACTIVE,
        )

        login_response = self.client.post(
            self.login_url,
            {"email": user.email,"password": "StrongPassword123!",},format="json",)

        self.assertEqual(login_response.status_code, 200)

        access = login_response.data["access"]
        refresh = login_response.data["refresh"]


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
