from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services


class ChestSerializer(serializers.Serializer):
    available = serializers.BooleanField()
    next_at = serializers.DateTimeField()


class PrizeSerializer(serializers.Serializer):
    coins = serializers.IntegerField()
    rarity = serializers.CharField()
    balance = serializers.IntegerField()
    next_at = serializers.DateTimeField()


class ChestView(APIView):
    """The free daily chest. GET tells if it is full, POST opens it."""

    @extend_schema(responses=ChestSerializer)
    def get(self, request):
        chest = {
            "available": services.is_available(request.user.pk),
            "next_at": services.next_opening(),
        }
        return Response(ChestSerializer(chest).data)

    @extend_schema(request=None, responses=PrizeSerializer)
    def post(self, request):
        prize, entry = services.claim(request.user.pk)
        result = {
            "coins": prize.coins,
            "rarity": prize.rarity,
            "balance": entry.balance_after,
            "next_at": services.next_opening(),
        }
        return Response(PrizeSerializer(result).data)
