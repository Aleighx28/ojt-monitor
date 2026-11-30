import csv
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.http import HttpResponse
from django.shortcuts import render
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsAdminOrCoordinator
from accomplishments.models import Accomplishment
from attendance.models import Attendance
from evaluations.models import Evaluation
from placements.services import visible_placements
from reports.services import (
    attendance_rows,
    evaluation_rows,
    missing_rows,
    monitoring_summary,
    progress_rows,
    window_from,
)


def staff_roles_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if request.user.role not in {User.Role.ADMINISTRATOR, User.Role.COORDINATOR}:
            return render(request, "reports/forbidden.html", status=403)
        return view(request, *args, **kwargs)

    return wrapped


class DashboardLoginView(LoginView):
    template_name = "reports/login.html"
    redirect_authenticated_user = True


def _csv(filename, header, rows):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(header)
    writer.writerows(rows)
    return response


def _attendance_queryset(user, params):
    date_from, date_to = window_from(params)
    queryset = Attendance.objects.filter(placement__in=visible_placements(user), date__range=(date_from, date_to))
    status_value = params.get("status")
    if status_value:
        queryset = queryset.filter(status=status_value)
    return queryset.order_by("date", "placement__intern__student_id"), date_from, date_to


@staff_roles_required
def dashboard(request):
    placements = visible_placements(request.user)
    rows = progress_rows(placements)
    date_from, date_to = window_from(request.GET, default_days=30)
    missing_placement_ids = {row["placement_id"] for row in missing_rows(placements, date_from, date_to)}
    return render(
        request,
        "reports/dashboard.html",
        {
            "rows": rows,
            "active_placements": sum(1 for row in rows if row["status"] == "active"),
            "pending_attendance": Attendance.objects.filter(placement__in=placements, status=Attendance.Status.PENDING).count(),
            "pending_accomplishments": Accomplishment.objects.filter(
                placement__in=placements,
                status=Accomplishment.Status.PENDING,
            ).count(),
            "meeting_hours": sum(1 for row in rows if row["is_complete"]),
            "missing_count": len(missing_placement_ids),
            "missing_placement_ids": missing_placement_ids,
        },
    )


@staff_roles_required
def attendance_report(request):
    queryset, date_from, date_to = _attendance_queryset(request.user, request.GET)
    return render(
        request,
        "reports/attendance.html",
        {
            "rows": attendance_rows(queryset),
            "date_from": date_from,
            "date_to": date_to,
            "status": request.GET.get("status", ""),
        },
    )


@staff_roles_required
def evaluation_report(request):
    queryset = Evaluation.objects.filter(placement__in=visible_placements(request.user))
    return render(request, "reports/evaluations.html", {"rows": evaluation_rows(queryset)})


@staff_roles_required
def missing_report(request):
    date_from, date_to = window_from(request.GET, default_days=30)
    rows = missing_rows(visible_placements(request.user), date_from, date_to)
    return render(
        request,
        "reports/missing.html",
        {"rows": rows, "date_from": date_from, "date_to": date_to},
    )


@staff_roles_required
def attendance_csv(request):
    queryset, _, _ = _attendance_queryset(request.user, request.GET)
    rows = [
        [
            row["student_id"],
            row["student"],
            row["organization"],
            row["date"].isoformat(),
            row["time_in"],
            row["time_out"],
            row["hours"],
            row["status"],
            "yes" if row["has_location"] else "no",
            row["latitude"] or "",
            row["longitude"] or "",
            row["validated_by"],
        ]
        for row in attendance_rows(queryset)
    ]
    return _csv(
        "attendance.csv",
        ["Student ID", "Student", "Organization", "Date", "Time in", "Time out", "Hours", "Status", "Location captured", "Latitude", "Longitude", "Validated by"],
        rows,
    )


@staff_roles_required
def progress_csv(request):
    rows = [
        [
            row["student_id"],
            row["student"],
            row["course"],
            row["organization"],
            row["supervisor"],
            row["status"],
            row["required_hours"],
            row["validated_hours"],
            row["remaining_hours"],
            row["completion_percentage"],
            row["final_assessment"],
            row["overall_rating"],
        ]
        for row in progress_rows(visible_placements(request.user))
    ]
    return _csv(
        "progress.csv",
        ["Student ID", "Student", "Course", "Organization", "Supervisor", "Status", "Required hours", "Validated hours", "Remaining hours", "Completion %", "Final assessment", "Overall rating"],
        rows,
    )


@staff_roles_required
def evaluations_csv(request):
    rows = [
        [
            row["student_id"],
            row["student"],
            row["organization"],
            row["supervisor"],
            row["technical_skill"],
            row["work_attitude"],
            row["punctuality"],
            row["communication"],
            row["initiative"],
            row["overall_rating"],
            row["final_assessment"],
            "yes" if row["is_final"] else "no",
            row["comments"],
        ]
        for row in evaluation_rows(Evaluation.objects.filter(placement__in=visible_placements(request.user)))
    ]
    return _csv(
        "evaluations.csv",
        ["Student ID", "Student", "Organization", "Supervisor", "Technical", "Attitude", "Punctuality", "Communication", "Initiative", "Overall", "Assessment", "Final", "Comments"],
        rows,
    )


class MonitoringView(APIView):
    permission_classes = [IsAdminOrCoordinator]

    def get(self, request):
        return Response(monitoring_summary(request.user))


class ProgressReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = progress_rows(visible_placements(request.user))
        return Response({"count": len(rows), "results": rows})


class AttendanceReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset, date_from, date_to = _attendance_queryset(request.user, request.query_params)
        rows = attendance_rows(queryset)
        return Response({"date_from": date_from, "date_to": date_to, "count": len(rows), "results": rows})


class EvaluationReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = evaluation_rows(Evaluation.objects.filter(placement__in=visible_placements(request.user)))
        return Response({"count": len(rows), "results": rows})


class MissingSubmissionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from, date_to = window_from(request.query_params)
        rows = missing_rows(visible_placements(request.user), date_from, date_to)
        return Response({"date_from": date_from, "date_to": date_to, "count": len(rows), "results": rows})
