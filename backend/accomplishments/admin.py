from django.contrib import admin

from accomplishments.models import Accomplishment, Attachment


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0
    readonly_fields = ("uploaded_at",)


@admin.register(Accomplishment)
class AccomplishmentAdmin(admin.ModelAdmin):
    list_display = ("placement", "date", "status", "validated_by", "updated_at")
    list_filter = ("status", "date")
    search_fields = ("placement__intern__student_id", "activities", "narrative")
    autocomplete_fields = ("placement", "validated_by")
    inlines = [AttachmentInline]
