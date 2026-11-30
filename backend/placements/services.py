from decimal import Decimal, ROUND_HALF_UP

from django.db.models import Count, DecimalField, IntegerField, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce


def annotate_placements(queryset):
    from accomplishments.models import Accomplishment
    from attendance.models import Attendance

    decimal_field = DecimalField(max_digits=7, decimal_places=2)
    zero = Value(Decimal("0.00"), output_field=decimal_field)
    approved_hours = (
        Attendance.objects.filter(placement=OuterRef("pk"), status=Attendance.Status.APPROVED)
        .values("placement")
        .annotate(total=Sum("hours"))
        .values("total")
    )
    pending_attendance = (
        Attendance.objects.filter(placement=OuterRef("pk"), status=Attendance.Status.PENDING)
        .values("placement")
        .annotate(total=Count("id"))
        .values("total")
    )
    pending_accomplishments = (
        Accomplishment.objects.filter(placement=OuterRef("pk"), status=Accomplishment.Status.PENDING)
        .values("placement")
        .annotate(total=Count("id"))
        .values("total")
    )
    return queryset.annotate(
        validated_hours_annotated=Coalesce(
            Subquery(approved_hours, output_field=decimal_field),
            zero,
            output_field=decimal_field,
        ),
        pending_attendance_count=Coalesce(
            Subquery(pending_attendance, output_field=IntegerField()),
            Value(0),
        ),
        pending_accomplishment_count=Coalesce(
            Subquery(pending_accomplishments, output_field=IntegerField()),
            Value(0),
        ),
    )


def visible_placements(user):
    from accounts.models import User
    from placements.models import Placement

    queryset = Placement.objects.select_related(
        "intern__user",
        "organization",
        "site",
        "supervisor__user",
        "coordinator",
    )
    if user.role == User.Role.INTERN:
        return queryset.filter(intern__user=user)
    if user.role == User.Role.SUPERVISOR:
        return queryset.filter(supervisor__user=user)
    if user.role in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}:
        return queryset
    return queryset.none()


def progress_payload(placement, validated_hours=None):
    from attendance.models import Attendance

    if validated_hours is None:
        validated_hours = (
            Attendance.objects.filter(placement=placement, status=Attendance.Status.APPROVED).aggregate(total=Sum("hours"))["total"]
            or Decimal("0.00")
        )
    validated = Decimal(validated_hours).quantize(Decimal("0.01"))
    required = Decimal(placement.required_hours).quantize(Decimal("0.01"))
    remaining = required - validated
    if remaining < 0:
        remaining = Decimal("0.00")
    if required > 0:
        percentage = (validated / required * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if percentage > Decimal("100"):
            percentage = Decimal("100.00")
    else:
        percentage = Decimal("0.00")
    return {
        "placement_id": placement.id,
        "required_hours": f"{required:.2f}",
        "validated_hours": f"{validated:.2f}",
        "remaining_hours": f"{remaining:.2f}",
        "completion_percentage": f"{percentage:.2f}",
        "is_complete": validated >= required and required > 0,
        "approved_days": Attendance.objects.filter(placement=placement, status=Attendance.Status.APPROVED).count(),
        "pending_days": Attendance.objects.filter(placement=placement, status=Attendance.Status.PENDING).count(),
    }
