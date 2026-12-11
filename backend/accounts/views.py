#from django.contrib.auth import authenticate
#from django.contrib.auth import get_user_model


# Rest
from rest_framework import viewsets, serializers, status, mixins
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework.exceptions import PermissionDenied


from .permissions import IsApprovedUser

# Models
from .models import (
    CustomUser,
)
from .serializers import (    
    RegistrationUserSerializer, LoginUserSerializer,
    MeUserSerializer, LogoutSerializer,)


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
        elif self.action =="logout":
            return LogoutSerializer
        return MeUserSerializer
    

    def get_permissions(self):
        if self.action in ("register", "login"):
            return [AllowAny()]

        elif self.action == "me":
            return [IsApprovedUser()]

        elif self.action == "logout":
            return [IsAuthenticated()]

        return [IsAdminUser()]

    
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


    @action(detail=False, methods=["post"])
    def login(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        refresh = RefreshToken.for_user(user)
        
        return Response({
            "message": "Login successful",
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": MeUserSerializer(user).data,
        },
        status=status.HTTP_200_OK,
    )

    @action(detail=False, methods=["get","patch"])
    def me(self, request):
        if request.method == "GET":
            serializer = self.get_serializer(request.user)
            return Response(serializer.data)
        
        serializer = self.get_serializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)
        
    @action(detail=False, methods=["post"])
    def logout(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        refresh_token = serializer.validated_data["refresh"]


        try:
            token = RefreshToken(refresh_token)

            token_user_id = token[api_settings.USER_ID_CLAIM]
            current_user_id = getattr(request.user, api_settings.USER_ID_FIELD,)

            if str(token_user_id) != str(current_user_id):
                raise serializers.ValidationError("Refresh token does not belong to this user.")

            token.blacklist()

        except TokenError:
            raise serializers.ValidationError("Invalid or expired refresh token.")

        return Response(
            {"message": "Logout successful"},
            status=status.HTTP_200_OK,)
       