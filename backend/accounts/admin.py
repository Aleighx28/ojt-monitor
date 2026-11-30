from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from accounts.models import InternProfile, SupervisorProfile, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ("username", "full_name", "role", "email", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("username", "first_name", "last_name", "email")
    fieldsets = DjangoUserAdmin.fieldsets + (("Internship role", {"fields": ("role", "phone")}),)
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        (None, {"fields": ("first_name", "last_name", "email", "role", "phone")}),
    )

    @admin.display(description="Name")
    def full_name(self, obj):
        return obj.display_name


@admin.register(InternProfile)
class InternProfileAdmin(admin.ModelAdmin):
    list_display = ("student_id", "user", "course", "year_level", "required_hours")
    search_fields = ("student_id", "user__first_name", "user__last_name", "course")
    list_filter = ("course", "year_level")
    autocomplete_fields = ("user",)


@admin.register(SupervisorProfile)
class SupervisorProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "organization", "position", "phone")
    search_fields = ("user__first_name", "user__last_name", "organization__name", "position")
    autocomplete_fields = ("user", "organization")
