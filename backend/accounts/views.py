#from django.contrib.auth import authenticate
#from django.contrib.auth import get_user_model


# Rest
from rest_framework import viewsets, serializers, status, mixins
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import (
    TokenError, InvalidToken,
)
from rest_framework_simplejwt.settings import api_settings
from rest_framework.exceptions import PermissionDenied
from .permissions import IsApprovedUser

#CSRF
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from .session_cookies import (
    REFRESH_COOKIE_NAME,
    set_refresh_cookie, clear_refresh_cookie,
    )


# Models
from .models import (
    CustomUser,
)
from .serializers import (
    RegistrationUserSerializer,
    LoginUserSerializer, MeUserSerializer,
)

# User
class UserViewSet(viewsets.GenericViewSet):
    queryset = CustomUser.objects.all()

    def get_serializer_class(self):
        if self.action == "register":
            return RegistrationUserSerializer
        elif self.action == "login":
            return LoginUserSerializer
        elif self.action == "me":
            return MeUserSerializer
        
        return MeUserSerializer


    def get_permissions(self):
        if self.action in (
            "register", "login",
            "refresh", "logout",):
            return [AllowAny()]

        if self.action == "me":
            return [IsApprovedUser()]

        return [IsAdminUser()]


    def get_authenticate_header(self, request):
        if getattr(self, "action", None) == "refresh":
            return 'Bearer realm="api"'

        return super().get_authenticate_header(request)

    
    @action(detail=False, methods=["post"])
    def register(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.save()

        return Response({
            "message": "Registration successful. Awaiting approval.",
            "status": user.status,
            "user": MeUserSerializer(user).data,
        },
        status=status.HTTP_201_CREATED,
    )


    @action(detail=False, methods=["post"], authentication_classes=[])
    @method_decorator(csrf_protect)
    def login(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        refresh = RefreshToken.for_user(user)
        
        response = Response(
            {
                "message": "Login successful",
                "access": str(refresh.access_token),
                "user": MeUserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )

        return set_refresh_cookie(response, refresh)


    @action(detail=False, methods=["get","patch"])
    def me(self, request):
        if request.method == "GET":
            serializer = self.get_serializer(request.user)
            return Response(serializer.data)
        
        serializer = self.get_serializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)


        
    @action(detail=False, methods=["post"], authentication_classes=[])
    @method_decorator(csrf_protect)
    def refresh(self, request):
        refresh_token = request.COOKIES.get(REFRESH_COOKIE_NAME)

        if not refresh_token:
            raise serializers.ValidationError({"refresh": "Refresh cookie is missing."})

        serializer = TokenRefreshSerializer(data={"refresh": refresh_token})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as error:
            raise InvalidToken(str(error)) from error

        response = Response({"access": serializer.validated_data["access"]})

        if "refresh" in serializer.validated_data:
            set_refresh_cookie(response, serializer.validated_data["refresh"],)

        return response

                
        
    @action(detail=False, methods=["post"], authentication_classes=[])
    @method_decorator(csrf_protect)
    def logout(self, request):
        refresh_token = request.COOKIES.get(REFRESH_COOKIE_NAME)

        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except TokenError:
                pass

        response = Response({"message": "Logout successful"},status=status.HTTP_200_OK)

        return clear_refresh_cookie(response)
