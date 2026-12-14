from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from config.health import healthz

admin.site.site_header = "OJT Monitoring Administration"
admin.site.site_title = "OJT Monitoring"
admin.site.index_title = "Internship, attendance, and evaluation records"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="dashboard"), name="home"),
    path("download/", RedirectView.as_view(url=settings.ANDROID_APK_DOWNLOAD_URL, permanent=False), name="download-apk"),
    path("download/apk/", RedirectView.as_view(url=settings.ANDROID_APK_DOWNLOAD_URL, permanent=False), name="download-apk-alias"),
    path("healthz", healthz, name="healthz"),
    path("healthz/", healthz, name="healthz-slash"),
    path("admin/", admin.site.urls),
    path("dashboard/", include("reports.urls")),
    path("api/auth/", include("accounts.auth_urls")),
    path("api/", include("accounts.urls")),
    path("api/", include("organizations.urls")),
    path("api/", include("placements.urls")),
    path("api/", include("attendance.urls")),
    path("api/", include("accomplishments.urls")),
    path("api/", include("evaluations.urls")),
    path("api/reports/", include("reports.api_urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
