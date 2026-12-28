from rest_framework import generics, pagination, serializers
from rest_framework.exceptions import NotFound

from .models import Entry


class EntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Entry
        fields = ("id", "kind", "amount", "balance_after", "created_at")


class EntryPagination(pagination.CursorPagination):
    page_size = 20
    ordering = "-id"

    def decode_cursor(self, request):
        cursor = super().decode_cursor(request)
        # REST framework gives the position to the database as it came.
        if cursor and cursor.position:
            try:
                int(cursor.position)
            except ValueError as error:
                raise NotFound from error
        return cursor

    def encode_cursor(self, cursor):
        """The app adds /api/ itself, so `next` is "ledger/?cursor=...", not a full link."""
        return super().encode_cursor(cursor).partition("/api/")[2]


class EntryListView(generics.ListAPIView):
    serializer_class = EntrySerializer
    pagination_class = EntryPagination
    # The schema reads the model from here.
    queryset = Entry.objects.none()

    def get_queryset(self):
        return Entry.objects.filter(user=self.request.user)
