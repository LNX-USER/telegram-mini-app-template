from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path("auth/", views.SignInView.as_view()),
    path("auth/refresh/", TokenRefreshView.as_view()),
    path("me/", views.MeView.as_view()),
    # The proxy blocks /api/bot/ from outside, see deploy/Caddyfile.
    path("bot/users/", views.BotUserView.as_view()),
    path("bot/users/ids/", views.BotUserIdsView.as_view()),
]
