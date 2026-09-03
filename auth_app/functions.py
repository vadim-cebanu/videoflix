"""Helpers for building account links and sending Videoflix account emails."""

from email.mime.image import MIMEImage

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

User = get_user_model()

LOGO_PATH = settings.BASE_DIR / "assets" / "Logo.png"


def build_link(user, path: str):
    """Build a signed frontend confirmation URL (uid + token) for `user`."""
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return f"{settings.FRONTEND_URL}/pages/auth/confirm_password.html?uid={uidb64}&token={token}"


def _send_templated_email(user, subject, template, link_context_key, link):
    """Render the text/html email templates for `template` and send them to `user`."""
    context = {"username": user.username, link_context_key: link}

    text_content = render_to_string(f"emails/{template}.txt", context)
    html_content = render_to_string(f"emails/{template}.html", context)

    message = EmailMultiAlternatives(
        subject=subject,
        body=text_content,
        from_email=None,
        to=[user.email],
        reply_to=[settings.SUPPORT_EMAIL],
    )
    message.attach_alternative(html_content, "text/html")
    with open(LOGO_PATH, "rb") as logo_file:
        logo = MIMEImage(logo_file.read())
    logo.add_header("Content-ID", "<videoflix_logo>")
    logo.add_header("Content-Disposition", "inline", filename="Logo.png")
    message.attach(logo)
    message.send(fail_silently=False)


def send_activation_email(user_id):
    """Send the account activation email to the user with `user_id`."""
    user = User.objects.get(pk=user_id)
    link = build_link(user, "activate")
    _send_templated_email(
        user, "Activate your Videoflix account", "activation", "activation_link", link
    )


def send_password_reset_email(user_id):
    """Send the password reset email to the user with `user_id`."""
    user = User.objects.get(pk=user_id)
    link = build_link(user, "confirm_password")
    _send_templated_email(
        user, "Reset your Videoflix password", "password_reset", "reset_link", link
    )
