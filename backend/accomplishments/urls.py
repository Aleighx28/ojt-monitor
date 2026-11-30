from rest_framework.routers import DefaultRouter

from accomplishments.views import AccomplishmentViewSet

router = DefaultRouter()
router.register("accomplishments", AccomplishmentViewSet, basename="accomplishment")

urlpatterns = router.urls
