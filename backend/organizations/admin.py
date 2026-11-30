from django.contrib import admin

from organizations.models import Organization, OrganizationSite


class OrganizationSiteInline(admin.TabularInline):
    model = OrganizationSite
    extra = 0


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "industry", "contact_person", "contact_email", "contact_phone", "is_approved")
    list_filter = ("is_approved", "industry")
    search_fields = ("name", "contact_person", "contact_email")
    inlines = [OrganizationSiteInline]


@admin.register(OrganizationSite)
class OrganizationSiteAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "address", "contact_person", "contact_phone")
    search_fields = ("name", "organization__name", "address")
    autocomplete_fields = ("organization",)
