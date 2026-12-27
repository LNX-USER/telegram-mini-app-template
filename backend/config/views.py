from django.conf import settings
from django.db import connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from shop.services.telegram import bot_username


@extend_schema(responses=inline_serializer("Health", {"status": serializers.CharField()}))
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health_check(request):
    """Fails with 500 when the database is down, so Docker can see it."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return Response({"status": "ok"})


@extend_schema(
    responses=inline_serializer(
        "Config",
        {"emulator": serializers.BooleanField(), "bot_username": serializers.CharField()},
    )
)
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def app_config(request):
    """What the app must know before it can draw anything."""
    return Response({"emulator": settings.EMULATOR, "bot_username": bot_username()})
