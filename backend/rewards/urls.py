from django.urls import path

from .views import ChestView

urlpatterns = [path("chest/", ChestView.as_view())]
