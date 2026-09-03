"""JWT authentication that also accepts the access token from an HttpOnly cookie."""

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError


class CookieJWTAuthentication(JWTAuthentication):
    """Authenticate using the `Authorization` header, falling back to the `access_token` cookie."""

    def authenticate(self, request):
        """Return `(user, token)` for a valid header or cookie token, else `None`."""
        header = self.get_header(request)
        if header is not None:
            raw_token = self.get_raw_token(header)
        else:
            raw_token = request.COOKIES.get("access_token")
        if raw_token is None:
            return None

        try:
            validated_token = self.get_validated_token(raw_token)
        except (InvalidToken, TokenError):
            return None

        return self.get_user(validated_token), validated_token
