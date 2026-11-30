from rest_framework.routers import DefaultRouter

from organizations.views import OrganizationSiteViewSet, OrganizationViewSet

router = DefaultRouter()
router.register("organizations", OrganizationViewSet, basename="organization")
router.register("sites", OrganizationSiteViewSet, basename="site")

urlpatterns = router.urls
