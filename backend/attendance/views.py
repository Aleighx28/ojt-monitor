from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from attendance.models import Attendance
from attendance.serializers import AttendanceSerializer, DecisionSerializer
from placements.services import visible_placements


def assert_can_validate(user, placement):
    if user.role == User.Role.SUPERVISOR:
        if placement.supervisor.user_id != user.id:
            raise PermissionDenied("You can only validate interns assigned to you.")
        return
    if user.role in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}:
        return
    raise PermissionDenied("Only the assigned supervisor, a coordinator, or an administrator can validate this record.")


class AttendanceViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_permissions(self):
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Attendance.objects.select_related(
            "placement__intern__user",
            "placement__organization",
            "placement__supervisor__user",
            "validated_by",
        ).filter(placement__in=visible_placements(self.request.user))
        placement = self.request.query_params.get("placement")
        status_value = self.request.query_params.get("status")
        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")
        if placement:
            queryset = queryset.filter(placement_id=placement)
        if status_value:
            queryset = queryset.filter(status=status_value)
        if date_from:
            queryset = queryset.filter(date__gte=date_from)
        if date_to:
            queryset = queryset.filter(date__lte=date_to)
        return queryset

    @action(detail=True, methods=["post"])
    def validate(self, request, pk=None):
        record = self.get_object()
        assert_can_validate(request.user, record.placement)
        if not record.time_in or not record.time_out:
            return Response({"detail": "Time in and time out are required before validation."}, status=400)
        decision = DecisionSerializer(data=request.data)
        decision.is_valid(raise_exception=True)
        record.status = decision.validated_data["status"]
        record.supervisor_remarks = decision.validated_data.get("remarks", "")
        record.validated_by = request.user
        record.validated_at = timezone.now()
        record.save()
        return Response(self.get_serializer(record).data)
