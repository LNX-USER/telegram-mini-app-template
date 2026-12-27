from django.conf import settings
from django.db import connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from telegram.bot_api import bot_username


class OpenView(APIView):
    """The API is closed by default. This is the way to open an endpoint."""

    authentication_classes = []
    permission_classes = [AllowAny]


class HealthView(OpenView):
    """Fails with 500 when the database is down, so Docker can see it."""

    @extend_schema(responses=inline_serializer("Health", {"status": serializers.CharField()}))
    def get(self, request):
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return Response({"status": "ok"})


class ConfigView(OpenView):
    """What the app must know before it can draw anything."""

    @extend_schema(
        responses=inline_serializer(
            "Config",
            {"emulator": serializers.BooleanField(), "bot_username": serializers.CharField()},
        )
    )
    def get(self, request):
        return Response({"emulator": settings.EMULATOR, "bot_username": bot_username()})
