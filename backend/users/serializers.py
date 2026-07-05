from django.db import IntegrityError
from rest_framework import serializers

from .models import CustomUser


class AuthRequestSerializer(serializers.Serializer):
    initData = serializers.CharField()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = (
            "telegram_id",
            "username",
            "avatar",
            "wallet",
            "balance",
            "referral_balance",
            "referral_code",
            "created_at",
        )
        read_only_fields = ("referral_code", "created_at")


class AuthResponseSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    user = UserSerializer()


class RegisterUserSerializer(serializers.ModelSerializer):
    referral_code = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = CustomUser
        fields = ("telegram_id", "username", "avatar", "referral_code")
        extra_kwargs = {
            "username": {"required": False, "allow_blank": True},
            "avatar": {"required": False, "allow_blank": True},
        }

    def create(self, validated_data):
        referral_code = validated_data.pop("referral_code", "").strip()
        telegram_id = validated_data["telegram_id"]
        username = validated_data.get("username") or f"user_{telegram_id}"
        avatar = validated_data.get("avatar") or CustomUser._meta.get_field(
            "avatar"
        ).default

        try:
            user, created = CustomUser.objects.update_or_create(
                telegram_id=telegram_id,
                defaults={
                    "username": username,
                    "avatar": avatar,
                },
            )
        except IntegrityError:
            user, created = CustomUser.objects.update_or_create(
                telegram_id=telegram_id,
                defaults={
                    "username": f"user_{telegram_id}",
                    "avatar": avatar,
                },
            )

        if referral_code and not user.referred_by:
            referrer = CustomUser.objects.filter(referral_code=referral_code).first()
            if referrer and referrer.telegram_id != user.telegram_id:
                user.referred_by = referrer
                user.save(update_fields=["referred_by"])

        user._is_newly_created = created
        return user


class UserIdListSerializer(serializers.Serializer):
    user_ids = serializers.ListField(child=serializers.IntegerField())


class RegisterUserResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    is_new_user = serializers.BooleanField()
    user = UserSerializer()
