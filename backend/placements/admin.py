from django.contrib import admin
from django.db.models import DecimalField, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from decimal import Decimal

from attendance.models import Attendance
from placements.models import Placement


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = (
        "intern",
        "organization",
        "supervisor",
        "coordinator",
        "status",
        "required_hours",
        "validated_hours",
        "start_date",
        "end_date",
    )
    list_filter = ("status", "organization")
    search_fields = ("intern__student_id", "intern__user__first_name", "intern__user__last_name", "organization__name")
    autocomplete_fields = ("intern", "organization", "site", "supervisor", "coordinator")

    def get_queryset(self, request):
        decimal_field = DecimalField(max_digits=7, decimal_places=2)
        approved = (
            Attendance.objects.filter(placement=OuterRef("pk"), status=Attendance.Status.APPROVED)
            .values("placement")
            .annotate(total=Sum("hours"))
            .values("total")
        )
        return (
            super()
            .get_queryset(request)
            .annotate(
                validated_hours_annotated=Coalesce(
                    Subquery(approved, output_field=decimal_field),
                    Value(Decimal("0.00")),
                    output_field=decimal_field,
                )
            )
        )

    @admin.display(description="Validated hours")
    def validated_hours(self, obj):
        return obj.validated_hours_annotated
