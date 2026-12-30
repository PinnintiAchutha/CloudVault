"""Root URL configuration for CloudVault."""
from __future__ import annotations

from importlib import import_module

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from config.health import HealthCheckView
from core.views import dashboard_home, landing_page


def _optional_include(module_path: str):
    """Include app URLs if the module has been registered."""
    try:
        import_module(module_path)
        return include(module_path)
    except ModuleNotFoundError:
        return []


urlpatterns = [
    path("", landing_page, name="landing"),
    path("dashboard/", dashboard_home, name="dashboard_home"),
    path("admin/", admin.site.urls),
    path("health/", HealthCheckView.as_view(), name="health_check"),
    # OpenAPI / Swagger local documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]

# Web & API module routes (dynamically wired as modules are enabled)
_MODULE_ROUTES = [
    ("auth/", "authentication.urls"),
    ("users/", "users.urls"),
    ("security/", "security.urls"),
    ("audit/", "audit.urls"),
    ("folders/", "folders.urls"),
    ("files/", "files.urls"),
    ("storage/", "storage.urls"),
    ("analytics/", "analytics.urls"),
    ("sharing/", "sharing.urls"),
    ("versioning/", "versioning.urls"),
    ("search/", "search.urls"),
    ("previews/", "previews.urls"),
    ("recyclebin/", "recyclebin.urls"),
    ("collaboration/", "collaboration.urls"),
    ("notifications/", "notifications.urls"),
    ("backups/", "backups.urls"),
    ("administration/", "administration.urls"),
]

for prefix, mod in _MODULE_ROUTES:
    try:
        import_module(mod)
        urlpatterns.append(path(prefix, include(mod)))
    except ModuleNotFoundError:
        pass
