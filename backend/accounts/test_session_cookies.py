from django.http import HttpResponse
from django.test import SimpleTestCase, override_settings

from .session_cookies import (
    REFRESH_COOKIE_NAME,
    REFRESH_COOKIE_PATH,
    set_refresh_cookie,
    clear_refresh_cookie,)


class SessionCookieTests(SimpleTestCase):

    @override_settings(DEBUG=True)
    def test_set_refresh_cookie(self):
        response = HttpResponse()

        set_refresh_cookie(response, "test-refresh-token")

        cookie = response.cookies[REFRESH_COOKIE_NAME]

        self.assertEqual(cookie.value, "test-refresh-token",)
        self.assertTrue(cookie["httponly"])
        self.assertFalse(cookie["secure"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(cookie["path"], REFRESH_COOKIE_PATH)


    @override_settings(DEBUG=False)
    def test_production_cookie_is_secure(self):
        response = HttpResponse()

        set_refresh_cookie(response, "test-refresh-token")

        cookie = response.cookies[REFRESH_COOKIE_NAME]

        self.assertTrue(cookie["secure"])


    def test_clear_refresh_cookie(self):
        response = HttpResponse()

        clear_refresh_cookie(response)

        cookie = response.cookies[REFRESH_COOKIE_NAME]

        self.assertEqual(cookie["max-age"], 0)
        self.assertEqual(cookie["path"], REFRESH_COOKIE_PATH)
