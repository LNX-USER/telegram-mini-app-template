from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework.decorators import api_view
from rest_framework import serializers
from rest_framework.response import Response


@extend_schema(
    responses=inline_serializer(
        name="HealthCheckResponse",
        fields={"status": serializers.CharField()},
    ),
    summary="Health check",
)
@api_view(["GET"])
def health_check(request):
    """Return a small response for uptime checks."""
    return Response({"status": "ok"})
