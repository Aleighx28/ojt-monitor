from django.contrib import admin

from evaluations.models import Evaluation


@admin.register(Evaluation)
class EvaluationAdmin(admin.ModelAdmin):
    list_display = ("placement", "supervisor", "overall_rating", "final_assessment", "is_final", "submitted_at")
    list_filter = ("is_final", "final_assessment")
    search_fields = ("placement__intern__student_id", "comments", "supervisor__user__last_name")
    autocomplete_fields = ("placement", "supervisor")
    readonly_fields = ("overall_rating", "submitted_at", "updated_at")
