from django.contrib import admin, messages
from unfold.admin import ModelAdmin

from .models import Order, Product
from .services import stars
from .services.telegram import TelegramError


@admin.register(Product)
class ProductAdmin(ModelAdmin):
    list_display = (
        "title_en",
        "kind",
        "price_stars",
        "price_coins",
        "price_ton",
        "position",
        "is_active",
    )
    list_editable = ("position", "is_active")
    list_filter = ("kind", "is_active")
    prepopulated_fields = {"slug": ("title_en",)}


@admin.register(Order)
class OrderAdmin(ModelAdmin):
    list_display = ("code", "user", "product", "method", "price", "status", "created_at")
    list_filter = ("status", "method", "created_at")
    search_fields = ("code", "external_id", "user__telegram_id", "user__username")
    list_select_related = ("user", "product")
    actions = ["refund_stars"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_refund_permission(self, request):
        return request.user.is_superuser

    @admin.action(description="Refund Stars", permissions=["refund"])
    def refund_stars(self, request, queryset):
        for order in queryset:
            try:
                stars.refund(order.code)
            except (ValueError, TelegramError) as error:
                self.message_user(request, f"{order.code}: {error}", messages.ERROR)
            else:
                self.message_user(request, f"{order.code}: refunded", messages.SUCCESS)
