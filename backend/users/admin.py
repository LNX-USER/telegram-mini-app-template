from django.contrib import admin

from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ("telegram_id", "username", "is_active", "is_staff", "created_at")
    list_filter = ("is_active", "is_staff", "created_at")
    readonly_fields = ("created_at",)
    search_fields = ("telegram_id", "username", "referral_code")
