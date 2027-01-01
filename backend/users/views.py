from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from telegram.bot_view import BotView

from .models import CustomUser
from .serializers import BotUserSerializer, UnreachableSerializer, UserSerializer
from .services import mark_reachable, mark_unreachable, sync_user


class MeView(APIView):
    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class BotUserView(BotView):
    """The bot reports everyone who pressed /start."""

    serializer_class = BotUserSerializer

    def post(self, request):
        user = sync_user(**self.validated(request))
        mark_reachable(user.pk)
        return Response({"status": "ok"})


class BotUserIdsView(BotView):
    """Recipients for a broadcast."""

    @extend_schema(responses={200: {"type": "object"}})
    def get(self, request):
        users = CustomUser.objects.filter(is_active=True, unreachable_since=None)
        return Response(
            {"user_ids": list(users.order_by("telegram_id").values_list("telegram_id", flat=True))}
        )


class BotUnreachableView(BotView):
    """A broadcast reports people who blocked the bot, the next one skips them."""

    serializer_class = UnreachableSerializer

    def post(self, request):
        mark_unreachable(self.validated(request)["user_ids"])
        return Response({"status": "ok"})
