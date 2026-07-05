import logging

from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models import CustomUser
from users.serializers import (
    AuthRequestSerializer,
    AuthResponseSerializer,
    RegisterUserResponseSerializer,
    RegisterUserSerializer,
    UserIdListSerializer,
    UserSerializer,
)
from users.services.auth_service import authenticate_telegram_user

logger = logging.getLogger(__name__)


class AuthAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=AuthRequestSerializer,
        responses={200: AuthResponseSerializer},
        summary="Authenticate with Telegram Mini App initData",
    )
    def post(self, request):
        init_data = request.data.get("initData")
        if not init_data:
            return Response({"error": "initData is required"}, status=400)

        try:
            result = authenticate_telegram_user(init_data)
        except Exception:
            logger.exception("Auth error")
            return Response({"error": "Internal server error"}, status=500)

        if result is None:
            return Response({"error": "Invalid initData"}, status=403)

        return Response(result, status=status.HTTP_200_OK)


class RegisterUserAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        request=RegisterUserSerializer,
        responses={200: RegisterUserResponseSerializer, 201: RegisterUserResponseSerializer},
        summary="Register or update a Telegram user",
    )
    def post(self, request):
        serializer = RegisterUserSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = serializer.save()
        except Exception:
            logger.exception("Error creating user")
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        is_new = getattr(user, "_is_newly_created", False)
        response_data = {
            "message": (
                "User registered successfully" if is_new else "User data updated"
            ),
            "is_new_user": is_new,
            "user": UserSerializer(user).data,
        }

        return Response(
            response_data,
            status=status.HTTP_201_CREATED if is_new else status.HTTP_200_OK,
        )


class UserIdsAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        responses={200: UserIdListSerializer},
        summary="List Telegram user IDs for bot broadcasts",
    )
    def get(self, request):
        user_ids = list(
            CustomUser.objects.filter(is_active=True)
            .order_by("telegram_id")
            .values_list("telegram_id", flat=True)
        )
        return Response({"user_ids": user_ids}, status=status.HTTP_200_OK)
