from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsAdminOrCoordinator
from accounts.protected import ProtectedDestroyMixin
from placements.models import Placement
from placements.serializers import PlacementSerializer
from placements.services import annotate_placements, progress_payload, visible_placements


class PlacementViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    serializer_class = PlacementSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_permissions(self):
        if self.action in {"create", "update", "partial_update", "destroy"}:
            return [IsAdminOrCoordinator()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = annotate_placements(visible_placements(self.request.user))
        status_value = self.request.query_params.get("status")
        organization = self.request.query_params.get("organization")
        intern = self.request.query_params.get("intern")
        if status_value:
            queryset = queryset.filter(status=status_value)
        if organization:
            queryset = queryset.filter(organization_id=organization)
        if intern:
            queryset = queryset.filter(intern_id=intern)
        return queryset

    @action(detail=True, methods=["get"])
    def progress(self, request, pk=None):
        placement = self.get_object()
        payload = progress_payload(placement, getattr(placement, "validated_hours_annotated", None))
        payload["student"] = placement.intern.user.display_name
        payload["student_id"] = placement.intern.student_id
        payload["course"] = placement.intern.course
        payload["organization"] = placement.organization.name
        payload["supervisor"] = placement.supervisor.user.display_name
        payload["status"] = placement.status
        payload["start_date"] = placement.start_date
        payload["end_date"] = placement.end_date
        return Response(payload)
