from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from accounts.models import User
from attendance.models import Attendance
from attendance.services import calculate_rendered_hours
from placements.models import Placement


class AttendanceSerializer(serializers.ModelSerializer):
    remarks = serializers.CharField(source="intern_remarks", required=False, allow_blank=True)
    intern_name = serializers.CharField(source="placement.intern.user.display_name", read_only=True)
    validated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Attendance
        fields = [
            "id",
            "placement",
            "intern_name",
            "date",
            "time_in",
            "time_out",
            "hours",
            "status",
            "latitude",
            "longitude",
            "location_accuracy",
            "remarks",
            "supervisor_remarks",
            "validated_by_name",
            "validated_at",
        ]
        read_only_fields = ["hours", "status", "supervisor_remarks", "validated_by_name", "validated_at"]
        extra_kwargs = {"placement": {"required": False}}
        # The placement/date constraint is checked in validate(). Leaving the
        # generated validator in place forces placement to be posted every time.
        validators = []

    def get_validated_by_name(self, obj):
        if obj.validated_by_id:
            return obj.validated_by.display_name
        return ""

    def _value(self, attrs, name):
        if name in attrs:
            return attrs[name]
        if self.instance is not None:
            return getattr(self.instance, name)
        return None

    def validate(self, attrs):
        request = self.context["request"]
        user = request.user
        placement = attrs.get("placement") or getattr(self.instance, "placement", None)
        if placement is None and user.role == User.Role.INTERN:
            active = list(Placement.objects.filter(intern__user=user, status=Placement.Status.ACTIVE)[:2])
            if len(active) != 1:
                raise serializers.ValidationError({"placement": "Select an active placement."})
            placement = active[0]
            attrs["placement"] = placement
        if placement is None:
            raise serializers.ValidationError({"placement": "Placement is required."})

        if user.role == User.Role.INTERN:
            if placement.intern.user_id != user.id:
                raise serializers.ValidationError({"placement": "You can only submit your own attendance."})
            if placement.status != Placement.Status.ACTIVE:
                raise serializers.ValidationError({"placement": "Submissions are accepted only for an active placement."})
            if self.instance and self.instance.status != Attendance.Status.PENDING:
                raise serializers.ValidationError("Validated attendance can no longer be edited.")
        elif user.role == User.Role.SUPERVISOR:
            raise serializers.ValidationError("Supervisors review attendance instead of editing the time record.")
        elif user.role not in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}:
            raise PermissionDenied("You cannot edit attendance.")

        day = self._value(attrs, "date")
        if day and (day < placement.start_date or day > placement.end_date):
            raise serializers.ValidationError({"date": "The date must fall within the placement period."})

        duplicate = Attendance.objects.filter(placement=placement, date=day)
        if self.instance:
            duplicate = duplicate.exclude(pk=self.instance.pk)
        if day and duplicate.exists():
            raise serializers.ValidationError({"date": "Attendance for this date already exists."})

        time_in = self._value(attrs, "time_in")
        time_out = self._value(attrs, "time_out")
        if not time_in or not time_out:
            raise serializers.ValidationError("Time in and time out are both required.")
        try:
            calculate_rendered_hours(time_in, time_out)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"time_out": exc.messages})

        latitude = self._value(attrs, "latitude")
        longitude = self._value(attrs, "longitude")
        accuracy = self._value(attrs, "location_accuracy")
        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError("Latitude and longitude must be submitted together.")
        if latitude is not None and not (Decimal("-90") <= latitude <= Decimal("90")):
            raise serializers.ValidationError({"latitude": "Latitude must be between -90 and 90."})
        if longitude is not None and not (Decimal("-180") <= longitude <= Decimal("180")):
            raise serializers.ValidationError({"longitude": "Longitude must be between -180 and 180."})
        if accuracy is not None and latitude is None:
            raise serializers.ValidationError({"location_accuracy": "Location accuracy requires coordinates."})
        return attrs


class DecisionSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[Attendance.Status.APPROVED, Attendance.Status.REJECTED])
    remarks = serializers.CharField(required=False, allow_blank=True)
