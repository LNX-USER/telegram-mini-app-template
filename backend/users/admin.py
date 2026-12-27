from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(ModelAdmin):
    list_display = ("telegram_id", "username", "first_name", "balance", "is_active", "created_at")
    list_filter = ("is_active", "is_staff", "created_at")
    search_fields = ("telegram_id", "username", "first_name", "referral_code")
    readonly_fields = ("balance", "referral_code", "referred_by", "created_at", "last_login")
    exclude = ("password",)
