from django.urls import path

from .views import EntryListView

urlpatterns = [path("ledger/", EntryListView.as_view())]
