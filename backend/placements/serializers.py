from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from accounts.models import User
from placements.models import Placement
from placements.services import progress_payload


class PlacementSerializer(serializers.ModelSerializer):
    intern_name = serializers.CharField(source="intern.user.display_name", read_only=True)
    student_id = serializers.CharField(source="intern.student_id", read_only=True)
    course = serializers.CharField(source="intern.course", read_only=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True)
    site_name = serializers.SerializerMethodField()
    supervisor_name = serializers.CharField(source="supervisor.user.display_name", read_only=True)
    coordinator_name = serializers.CharField(source="coordinator.display_name", read_only=True)
    validated_hours = serializers.SerializerMethodField()
    remaining_hours = serializers.SerializerMethodField()
    completion_percentage = serializers.SerializerMethodField()
    is_complete = serializers.SerializerMethodField()
    pending_attendance_count = serializers.SerializerMethodField()
    pending_accomplishment_count = serializers.SerializerMethodField()
    required_hours = serializers.DecimalField(max_digits=7, decimal_places=2, required=False)
    coordinator = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role__in=[User.Role.COORDINATOR, User.Role.ADMINISTRATOR]),
        required=False,
    )

    class Meta:
        model = Placement
        fields = [
            "id",
            "intern",
            "intern_name",
            "student_id",
            "course",
            "organization",
            "organization_name",
            "site",
            "site_name",
            "supervisor",
            "supervisor_name",
            "coordinator",
            "coordinator_name",
            "start_date",
            "end_date",
            "required_hours",
            "status",
            "notes",
            "validated_hours",
            "remaining_hours",
            "completion_percentage",
            "is_complete",
            "pending_attendance_count",
            "pending_accomplishment_count",
        ]

    def get_site_name(self, obj):
        return obj.site.name if obj.site_id else ""

    def _progress(self, obj):
        cached = getattr(obj, "_progress_cache", None)
        if cached is None:
            validated = getattr(obj, "validated_hours_annotated", None)
            cached = progress_payload(obj, None if validated is None else validated)
            obj._progress_cache = cached
        return cached

    def get_validated_hours(self, obj):
        return self._progress(obj)["validated_hours"]

    def get_remaining_hours(self, obj):
        return self._progress(obj)["remaining_hours"]

    def get_completion_percentage(self, obj):
        return self._progress(obj)["completion_percentage"]

    def get_is_complete(self, obj):
        return self._progress(obj)["is_complete"]

    def get_pending_attendance_count(self, obj):
        annotated = getattr(obj, "pending_attendance_count", None)
        if annotated is not None and hasattr(obj, "validated_hours_annotated"):
            return annotated
        return self._progress(obj)["pending_days"]

    def get_pending_accomplishment_count(self, obj):
        if hasattr(obj, "validated_hours_annotated"):
            return obj.pending_accomplishment_count
        return 0

    def validate(self, attrs):
        request = self.context["request"]
        instance = self.instance or Placement()
        merged = {
            "intern": attrs.get("intern", getattr(instance, "intern", None)),
            "organization": attrs.get("organization", getattr(instance, "organization", None)),
            "site": attrs.get("site", getattr(instance, "site", None)),
            "supervisor": attrs.get("supervisor", getattr(instance, "supervisor", None)),
            "coordinator": attrs.get("coordinator", getattr(instance, "coordinator", None)),
            "start_date": attrs.get("start_date", getattr(instance, "start_date", None)),
            "end_date": attrs.get("end_date", getattr(instance, "end_date", None)),
            "required_hours": attrs.get("required_hours", getattr(instance, "required_hours", None)),
            "status": attrs.get("status", getattr(instance, "status", Placement.Status.PENDING)),
        }
        if merged["required_hours"] is None and merged["intern"] is not None:
            merged["required_hours"] = merged["intern"].required_hours
            attrs["required_hours"] = merged["required_hours"]
        if merged["coordinator"] is None and request.user.role in {User.Role.COORDINATOR, User.Role.ADMINISTRATOR}:
            merged["coordinator"] = request.user
            attrs["coordinator"] = request.user
        for field, value in merged.items():
            setattr(instance, field, value)
        try:
            instance.clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict or exc.messages)
        return attrs
