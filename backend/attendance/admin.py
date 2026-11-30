from django.contrib import admin
from django.utils import timezone

from attendance.models import Attendance


@admin.action(description="Approve selected attendance")
def approve_attendance(modeladmin, request, queryset):
    updated = 0
    for record in queryset:
        if record.time_in and record.time_out:
            record.status = Attendance.Status.APPROVED
            record.validated_by = request.user
            record.validated_at = timezone.now()
            record.save()
            updated += 1
    modeladmin.message_user(request, f"Approved {updated} attendance record(s).")


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("placement", "date", "time_in", "time_out", "hours", "status", "has_location", "validated_by")
    list_filter = ("status", "date")
    search_fields = ("placement__intern__student_id", "placement__intern__user__first_name", "placement__intern__user__last_name")
    autocomplete_fields = ("placement", "validated_by")
    actions = [approve_attendance]

    @admin.display(boolean=True, description="Location")
    def has_location(self, obj):
        return obj.latitude is not None and obj.longitude is not None
