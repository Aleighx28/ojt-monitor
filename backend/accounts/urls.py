from rest_framework.routers import DefaultRouter

from accounts.views import InternViewSet, SupervisorViewSet

router = DefaultRouter()
router.register("interns", InternViewSet, basename="intern")
router.register("supervisors", SupervisorViewSet, basename="supervisor")

urlpatterns = router.urls
