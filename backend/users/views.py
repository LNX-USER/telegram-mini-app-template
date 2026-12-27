import logging

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import CustomUser
from .permissions import IsBot
from .serializers import (
    BotUserCreatedSerializer,
    BotUserSerializer,
    SessionSerializer,
    SignInSerializer,
    UserIdsSerializer,
    UserSerializer,
)
from .services.accounts import sync_user
from .services.init_data import InvalidInitData, check_init_data

logger = logging.getLogger(__name__)


class SignInView(APIView):
    """Exchange Telegram init data for an access and a refresh token."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(request=SignInSerializer, responses=SessionSerializer)
    def post(self, request):
        serializer = SignInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            data = check_init_data(
                serializer.validated_data["init_data"],
                settings.TELEGRAM_BOT_TOKEN,
                settings.TELEGRAM_AUTH_MAX_AGE_SECONDS,
            )
        except InvalidInitData as error:
            logger.warning("Sign in refused: %s", error)
            raise PermissionDenied("Telegram data is not valid. Reopen the app.") from error

        user, _ = sync_user(
            telegram_id=data.user["id"],
            username=data.user.get("username", ""),
            first_name=data.user.get("first_name", ""),
            avatar=data.user.get("photo_url", ""),
            start_param=data.start_param,
        )
        if not user.is_active:
            raise PermissionDenied("This account is blocked.")

        refresh = RefreshToken.for_user(user)
        session = {"access": str(refresh.access_token), "refresh": str(refresh), "user": user}
        return Response(SessionSerializer(session).data)


class MeView(APIView):
    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class BotUserView(APIView):
    """The bot reports everyone who pressed /start."""

    authentication_classes = []
    permission_classes = [IsBot]

    @extend_schema(request=BotUserSerializer, responses=BotUserCreatedSerializer)
    def post(self, request):
        serializer = BotUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        _, created = sync_user(**serializer.validated_data)
        return Response({"created": created})


class BotUserIdsView(APIView):
    """Recipients for a broadcast."""

    authentication_classes = []
    permission_classes = [IsBot]

    @extend_schema(responses=UserIdsSerializer)
    def get(self, request):
        users = CustomUser.objects.filter(is_active=True).order_by("telegram_id")
        return Response({"user_ids": list(users.values_list("telegram_id", flat=True))})
