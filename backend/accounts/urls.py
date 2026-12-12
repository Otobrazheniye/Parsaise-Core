from django.urls import include, path
from rest_framework.routers import DefaultRouter
#from rest_framework_simplejwt.views import TokenRefreshView

from .csrf import csrf_cookie
from .views import (
    UserViewSet,
    )


router = DefaultRouter()


# Users
router.register("users", UserViewSet, basename="user")


urlpatterns = [
    path("", include(router.urls)),
#    path("users/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("users/csrf/", csrf_cookie, name="csrf_cookie"),
]