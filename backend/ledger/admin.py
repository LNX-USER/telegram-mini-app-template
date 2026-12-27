from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Entry


@admin.register(Entry)
class EntryAdmin(ModelAdmin):
    list_display = ("created_at", "user", "kind", "amount", "balance_after", "key")
    list_filter = ("kind", "created_at")
    search_fields = ("user__telegram_id", "user__username", "key")
    list_select_related = ("user",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
