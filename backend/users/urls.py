from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import AuthAPIView, RegisterUserAPIView, UserIdsAPIView

urlpatterns = [
    path("auth/", AuthAPIView.as_view(), name="auth"),
    path("register/", RegisterUserAPIView.as_view(), name="register"),
    path("ids/", UserIdsAPIView.as_view(), name="user_ids"),
    path("jwt/create/", TokenObtainPairView.as_view(), name="jwt_create"),
    path("jwt/refresh/", TokenRefreshView.as_view(), name="jwt_refresh"),
]
