"""Serializers for registration, login, and password reset/confirm flows."""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()
GENERIC_ERROR = "Please check your input and try again!"


class RegistrationSerializer(serializers.ModelSerializer):
    """Validate and create a new, inactive user account."""

    confirmed_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["username", "email", "password", "confirmed_password"]
        extra_kwargs = {
            "password": {"write_only": True},
            "email": {"required": True},
            "username": {"required": False},
        }

    def validate(self, attrs):
        """Ensure the password and its confirmation match."""
        if attrs["password"] != attrs["confirmed_password"]:
            raise serializers.ValidationError(GENERIC_ERROR)
        return attrs

    def validate_email(self, value):
        """Reject emails that are already registered."""
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(GENERIC_ERROR)
        return value

    def create(self, validated_data):
        """Create an inactive user with a hashed password, pending activation."""
        validated_data.pop("confirmed_password")
        email = validated_data["email"]
        username = validated_data.get("username") or email

        user = User(username=username, email=email, is_active=False)
        user.set_password(validated_data["password"])
        user.save()
        return user


class PasswordResetSerializer(serializers.Serializer):
    """Validate the email address for a password reset request."""

    email = serializers.EmailField()


class PasswordConfirmSerializer(serializers.Serializer):
    """Validate the new password pair for a password reset confirmation."""

    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """Ensure the new password and its confirmation match."""
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(GENERIC_ERROR)
        return attrs


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Obtain a token pair using either username or email plus password."""

    email = serializers.EmailField(required=False)
    password = serializers.CharField(write_only=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.username_field].required = False

    def validate(self, attrs):
        """Resolve the user by username or email and authenticate with the password."""
        username = attrs.get("username")
        email = attrs.get("email")
        password = attrs.get("password")

        if not username and not email:
            raise serializers.ValidationError("Username or email is required")

        try:
            if email:
                user = User.objects.get(email=email)
            else:
                user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid credentials")

        if not user.check_password(password):
            raise serializers.ValidationError("Invalid credentials")

        data = super().validate({"username": user.username, "password": password})
        return data
