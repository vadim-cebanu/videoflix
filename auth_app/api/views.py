"""API views for registration, activation, login, logout, and password reset."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.utils.http import urlsafe_base64_decode
import django_rq
from rest_framework import status
from rest_framework.request import Request
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import (
    RegistrationSerializer,
    CustomTokenObtainPairSerializer,
    PasswordResetSerializer,
    PasswordConfirmSerializer,
)
from ..functions import send_activation_email, send_password_reset_email

User = get_user_model()

COOKIE_SECURE = not settings.DEBUG
COOKIE_DOMAIN = None if settings.DEBUG else ".vadimcebanu.dev"


class RegistrationView(APIView):
    """Register a new user and queue their activation email."""

    permission_classes = [AllowAny]

    def post(self, request):
        """Create the user and enqueue the activation email once the transaction commits."""
        serializer = RegistrationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = serializer.save()
        # Queue the email only after the DB transaction is committed
        transaction.on_commit(
            lambda: django_rq.get_queue("default").enqueue(send_activation_email, user.pk)
        )
        return Response(
            {"detail": "User created successfully. Please check your email."},
            status=status.HTTP_201_CREATED,
        )


class ActivateAccountView(APIView):
    """Activate a user account from an emailed uid/token link."""

    permission_classes = [AllowAny]

    def get(self, request, uidb64, token):
        """Validate the uid/token pair and mark the account active."""
        user = self._get_user(uidb64)
        if user is None or not default_token_generator.check_token(user, token):
            return Response(
                {"message": "Invalid or expired activation link."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user.is_active:
            return Response({"message": "Account is already activated."})

        user.is_active = True
        user.save(update_fields=["is_active"])
        return Response({"message": "Account successfully activated."})

    def _get_user(self, uidb64):
        """Decode the uid back into a User, or None if it is invalid."""
        try:
            uid = urlsafe_base64_decode(uidb64).decode()
            return User.objects.get(pk=uid)
        except (User.DoesNotExist, ValueError, TypeError):
            return None


class PasswordResetView(APIView):
    """Send a password reset email if the given address matches a user."""

    permission_classes = [AllowAny]

    def post(self, request):
        """Queue the reset email; always respond as if the email was sent to avoid leaking accounts."""
        serializer = PasswordResetSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data["email"]
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            user = None

        if user is not None:
            django_rq.get_queue("default").enqueue(send_password_reset_email, user.pk)

        return Response({"detail": "An email has been sent to reset your password."})


class PasswordConfirmView(APIView):
    """Set a new password from an emailed uid/token link."""

    permission_classes = [AllowAny]

    def post(self, request, uidb64, token):
        """Validate the uid/token pair and update the user's password."""
        serializer = PasswordConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = self._get_user(uidb64)
        if user is None or not default_token_generator.check_token(user, token):
            return Response(
                {"detail": "Invalid or expired reset link."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        return Response({"detail": "Your Password has been successfully reset."})

    def _get_user(self, uidb64):
        """Decode the uid back into a User, or None if it is invalid."""
        try:
            uid = urlsafe_base64_decode(uidb64).decode()
            return User.objects.get(pk=uid)
        except (User.DoesNotExist, ValueError, TypeError):
            return None


class CookieTokenObtainPairView(TokenObtainPairView):
    """Log in and set the access/refresh JWTs as HttpOnly cookies."""

    serializer_class = CustomTokenObtainPairSerializer

    def post(self, request: Request, *args, **kwargs):
        """Authenticate the credentials and return the tokens via cookies instead of the body."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh = serializer.validated_data["refresh"]
        access = serializer.validated_data["access"]

        response = Response({"message": "Login Successfully!"})
        response.set_cookie(
            key="access_token",
            value=str(access),
            httponly=True,
            secure=COOKIE_SECURE,
            samesite="Lax",
            domain=COOKIE_DOMAIN,
        )
        response.set_cookie(
            key="refresh_token",
            value=str(refresh),
            httponly=True,
            secure=COOKIE_SECURE,
            samesite="Lax",
            domain=COOKIE_DOMAIN,
        )
        return response


class CookieTokenRefreshView(TokenRefreshView):
    """Refresh the access token cookie using the refresh token cookie."""

    def post(self, request: Request, *args, **kwargs):
        """Read the refresh token from cookies and issue a new access token cookie."""
        refresh_token = request.COOKIES.get("refresh_token")
        if refresh_token is None:
            return Response(
                {"detail": "Refresh token not found!"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.get_serializer(data={"refresh": refresh_token})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError:
            return Response(
                {"detail": "Refresh token invalid!"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        access_token = serializer.validated_data.get("access")
        response = Response({"message": "access token refreshed!"})
        response.set_cookie(
            key="access_token",
            value=access_token,
            httponly=True,
            secure=COOKIE_SECURE,
            samesite="Lax",
            domain=COOKIE_DOMAIN,
        )
        return response


class LogoutView(APIView):
    """Log out by blacklisting the refresh token and clearing auth cookies."""

    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        """Blacklist the refresh token, if present, and delete both auth cookies."""
        refresh_token = request.COOKIES.get("refresh_token")
        if refresh_token:
            try:
                RefreshToken(refresh_token).blacklist()
            except TokenError:
                pass

        response = Response(
            {
                "detail": "Log-Out successfully! All Tokens will be deleted. "
                "Refresh token is now invalid."
            }
        )
        response.delete_cookie("access_token", domain=COOKIE_DOMAIN)
        response.delete_cookie("refresh_token", domain=COOKIE_DOMAIN)
        return response
