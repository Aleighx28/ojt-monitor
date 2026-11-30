from datetime import datetime, timedelta

from django.utils import timezone

from placements.models import Placement
from placements.services import annotate_placements, progress_payload, visible_placements


def parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def window_from(params, default_days=30):
    today = timezone.localdate()
    date_to = parse_date(params.get("date_to")) or today
    date_from = parse_date(params.get("date_from")) or (date_to - timedelta(days=default_days))
    if date_from > date_to:
        date_from, date_to = date_to, date_from
    return date_from, date_to


def weekday_dates(start, end):
    if start is None or end is None or end < start:
        return []
    days = []
    current = start
    while current <= end:
        if current.weekday() < 5:
            days.append(current)
        current += timedelta(days=1)
    return days


def missing_for(placement, date_from, date_to):
    from accomplishments.models import Accomplishment
    from attendance.models import Attendance

    start = max(placement.start_date, date_from)
    end = min(placement.end_date, date_to)
    expected = weekday_dates(start, end)
    attendance_dates = set(
        Attendance.objects.filter(placement=placement, date__range=(start, end)).values_list("date", flat=True)
    )
    accomplishment_dates = set(
        Accomplishment.objects.filter(placement=placement, date__range=(start, end)).values_list("date", flat=True)
    )
    missing_attendance = [day for day in expected if day not in attendance_dates]
    missing_accomplishments = [day for day in expected if day not in accomplishment_dates]
    return {
        "placement_id": placement.id,
        "student": placement.intern.user.display_name,
        "student_id": placement.intern.student_id,
        "organization": placement.organization.name,
        "expected_days": len(expected),
        "missing_attendance_count": len(missing_attendance),
        "missing_accomplishment_count": len(missing_accomplishments),
        "missing_attendance_dates": missing_attendance[:12],
        "missing_accomplishment_dates": missing_accomplishments[:12],
    }


def missing_rows(placements, date_from, date_to):
    rows = []
    for placement in placements.filter(status=Placement.Status.ACTIVE).select_related("intern__user", "organization"):
        report = missing_for(placement, date_from, date_to)
        if report["missing_attendance_count"] or report["missing_accomplishment_count"]:
            rows.append(report)
    return rows


def progress_rows(placements):
    rows = []
    for placement in annotate_placements(placements):
        progress = progress_payload(placement, placement.validated_hours_annotated)
        latest = placement.evaluations.order_by("-is_final", "-submitted_at").first()
        rows.append(
            {
                "placement_id": placement.id,
                "student": placement.intern.user.display_name,
                "student_id": placement.intern.student_id,
                "course": placement.intern.course,
                "organization": placement.organization.name,
                "supervisor": placement.supervisor.user.display_name,
                "status": placement.status,
                "start_date": placement.start_date,
                "end_date": placement.end_date,
                "required_hours": progress["required_hours"],
                "validated_hours": progress["validated_hours"],
                "remaining_hours": progress["remaining_hours"],
                "completion_percentage": progress["completion_percentage"],
                "is_complete": progress["is_complete"],
                "pending_attendance": placement.pending_attendance_count,
                "pending_accomplishments": placement.pending_accomplishment_count,
                "final_assessment": latest.get_final_assessment_display() if latest else "",
                "overall_rating": f"{latest.overall_rating:.2f}" if latest else "",
            }
        )
    return rows


def attendance_rows(queryset):
    rows = []
    for record in queryset.select_related("placement__intern__user", "placement__organization", "validated_by"):
        rows.append(
            {
                "id": record.id,
                "student": record.placement.intern.user.display_name,
                "student_id": record.placement.intern.student_id,
                "organization": record.placement.organization.name,
                "date": record.date,
                "time_in": record.time_in.strftime("%H:%M"),
                "time_out": record.time_out.strftime("%H:%M"),
                "hours": f"{record.hours:.2f}",
                "status": record.status,
                "latitude": None if record.latitude is None else f"{record.latitude:.6f}",
                "longitude": None if record.longitude is None else f"{record.longitude:.6f}",
                "has_location": record.latitude is not None and record.longitude is not None,
                "remarks": record.intern_remarks,
                "supervisor_remarks": record.supervisor_remarks,
                "validated_by": record.validated_by.display_name if record.validated_by_id else "",
            }
        )
    return rows


def evaluation_rows(queryset):
    rows = []
    for record in queryset.select_related("placement__intern__user", "placement__organization", "supervisor__user"):
        rows.append(
            {
                "id": record.id,
                "student": record.placement.intern.user.display_name,
                "student_id": record.placement.intern.student_id,
                "organization": record.placement.organization.name,
                "supervisor": record.supervisor.user.display_name,
                "technical_skill": record.technical_skill,
                "work_attitude": record.work_attitude,
                "punctuality": record.punctuality,
                "communication": record.communication,
                "initiative": record.initiative,
                "overall_rating": f"{record.overall_rating:.2f}",
                "final_assessment": record.get_final_assessment_display(),
                "comments": record.comments,
                "is_final": record.is_final,
                "submitted_at": record.submitted_at,
            }
        )
    return rows


def monitoring_summary(user):
    from accomplishments.models import Accomplishment
    from attendance.models import Attendance

    placements = visible_placements(user)
    rows = progress_rows(placements)
    today = timezone.localdate()
    missing = missing_rows(placements, today - timedelta(days=30), today)
    return {
        "active_placements": sum(1 for row in rows if row["status"] == Placement.Status.ACTIVE),
        "pending_placements": sum(1 for row in rows if row["status"] == Placement.Status.PENDING),
        "completed_placements": sum(1 for row in rows if row["status"] == Placement.Status.COMPLETED),
        "students_meeting_hours": sum(1 for row in rows if row["is_complete"]),
        "pending_attendance": Attendance.objects.filter(placement__in=placements, status=Attendance.Status.PENDING).count(),
        "pending_accomplishments": Accomplishment.objects.filter(
            placement__in=placements,
            status=Accomplishment.Status.PENDING,
        ).count(),
        "students_with_missing_submissions": len(missing),
        "placements": rows,
    }
