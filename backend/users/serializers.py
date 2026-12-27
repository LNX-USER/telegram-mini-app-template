from rest_framework import serializers

from .models import CustomUser


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ("telegram_id", "username", "first_name", "avatar", "balance", "referral_code")
        read_only_fields = fields


class SignInSerializer(serializers.Serializer):
    init_data = serializers.CharField(max_length=8192)


class SessionSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = UserSerializer()


class BotUserSerializer(serializers.Serializer):
    telegram_id = serializers.IntegerField(min_value=1)
    username = serializers.CharField(max_length=64, allow_blank=True, default="")
    first_name = serializers.CharField(max_length=128, allow_blank=True, default="")
    start_param = serializers.CharField(max_length=512, allow_blank=True, default="")


class BotUserCreatedSerializer(serializers.Serializer):
    created = serializers.BooleanField()


class UserIdsSerializer(serializers.Serializer):
    user_ids = serializers.ListField(child=serializers.IntegerField())
