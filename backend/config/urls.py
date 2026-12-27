from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from .views import app_config, health_check

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check),
    path("api/config/", app_config),
    path("api/", include("users.urls")),
    path("api/", include("ledger.urls")),
    path("api/", include("shop.urls")),
    path("api/", include("rewards.urls")),
]

if settings.EMULATOR:
    urlpatterns += [path("api/dev/", include("emulator.urls"))]

if settings.DEBUG:
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(permission_classes=[]), name="schema"),
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema", permission_classes=[])),
    ]
