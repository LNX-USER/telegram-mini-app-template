from django.conf import settings
from django.utils.crypto import constant_time_compare
from rest_framework.permissions import BasePermission


class IsBot(BasePermission):
    """Lets in only our own bot, which sends the shared secret in a header."""

    def has_permission(self, request, view):
        secret = request.headers.get("X-Bot-Secret", "")
        return bool(settings.BOT_SECRET) and constant_time_compare(secret, settings.BOT_SECRET)
