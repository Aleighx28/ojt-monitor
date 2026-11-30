from django.urls import path

from reports.views import AttendanceReportView, EvaluationReportView, MissingSubmissionView, MonitoringView, ProgressReportView

urlpatterns = [
    path("monitoring/", MonitoringView.as_view(), name="monitoring-report"),
    path("progress/", ProgressReportView.as_view(), name="progress-report"),
    path("attendance/", AttendanceReportView.as_view(), name="attendance-report-api"),
    path("evaluations/", EvaluationReportView.as_view(), name="evaluation-report-api"),
    path("missing-submissions/", MissingSubmissionView.as_view(), name="missing-submissions"),
]
