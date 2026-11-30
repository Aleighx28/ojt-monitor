from rest_framework.routers import DefaultRouter

from placements.views import PlacementViewSet

router = DefaultRouter()
router.register("placements", PlacementViewSet, basename="placement")

urlpatterns = router.urls
