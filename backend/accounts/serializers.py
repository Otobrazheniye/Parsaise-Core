from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

#from .models import(
#    ,) 

#User
CustomUser = get_user_model()


class RegistrationUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8, trim_whitespace=False, style={"input_type": "password"},)
    
    class Meta: 
        model = CustomUser
        fields = (
            "id", "email", 
            "password", "full_name",
            "company", "created_at",  
        )

        read_only_fields = ("id", "created_at")

    def validate_email(self, value):
        email = value.strip().lower()

        if CustomUser.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "A user with this email already exists."
            )

        return email

    def validate(self, attrs):
        candidate = CustomUser(
            email=attrs["email"],
            full_name=attrs.get("full_name", ""),
            company=attrs.get("company", ""),
        )

        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": error.messages})

        return attrs

    def create(self, validated_data):
        return CustomUser.objects.create_user(**validated_data)



class LoginUserSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password =  serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        password = attrs["password"]

        user = authenticate(
            request=self.context.get("request"),
            email=email, password=password,)

        if user is None:
            raise serializers.ValidationError("Invalid email or password.")

        if user.status != CustomUser.Status.ACTIVE:
            raise serializers.ValidationError(
                "Account is awaiting administrator approval."
            )

        attrs["user"] = user
        return attrs



class MeUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = (
            "id", "email", 
            "full_name", "company", 
            "created_at",  
        )
        
        read_only_fields = ("id", "email", "created_at")


#class LogoutSerializer(serializers.Serializer):
#    refresh = serializers.CharField(write_only=True, trim_whitespace=False,)

