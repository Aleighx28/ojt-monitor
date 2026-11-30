from django.contrib.auth.views import LogoutView
from django.urls import path

from reports.views import (
    DashboardLoginView,
    attendance_csv,
    attendance_report,
    dashboard,
    evaluation_report,
    evaluations_csv,
    missing_report,
    progress_csv,
)

urlpatterns = [
    path("login/", DashboardLoginView.as_view(), name="dashboard-login"),
    path("logout/", LogoutView.as_view(), name="dashboard-logout"),
    path("", dashboard, name="dashboard"),
    path("attendance/", attendance_report, name="attendance-report"),
    path("evaluations/", evaluation_report, name="evaluation-report"),
    path("missing/", missing_report, name="missing-report"),
    path("attendance.csv", attendance_csv, name="attendance-csv"),
    path("progress.csv", progress_csv, name="progress-csv"),
    path("evaluations.csv", evaluations_csv, name="evaluations-csv"),
]
