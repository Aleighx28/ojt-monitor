from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from accounts.models import User


class Placement(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        WITHDRAWN = "withdrawn", "Withdrawn"

    intern = models.ForeignKey("accounts.InternProfile", on_delete=models.PROTECT, related_name="placements")
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="placements",
    )
    site = models.ForeignKey(
        "organizations.OrganizationSite",
        on_delete=models.PROTECT,
        related_name="placements",
        null=True,
        blank=True,
    )
    supervisor = models.ForeignKey(
        "accounts.SupervisorProfile",
        on_delete=models.PROTECT,
        related_name="placements",
    )
    coordinator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="coordinated_placements",
        limit_choices_to=Q(role__in=[User.Role.COORDINATOR, User.Role.ADMINISTRATOR]),
    )
    start_date = models.DateField()
    end_date = models.DateField()
    required_hours = models.DecimalField(max_digits=7, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-start_date", "intern__student_id"]

    def clean(self):
        errors = {}
        if self.start_date and self.end_date and self.end_date < self.start_date:
            errors["end_date"] = "End date must be on or after the start date."
        if self.organization_id and not self.organization.is_approved:
            errors["organization"] = "Students can only be placed in an approved organization."
        if self.supervisor_id and self.organization_id and self.supervisor.organization_id != self.organization_id:
            errors["supervisor"] = "Supervisor must belong to the assigned organization."
        if self.site_id and self.organization_id and self.site.organization_id != self.organization_id:
            errors["site"] = "Site must belong to the assigned organization."
        if self.coordinator_id and self.coordinator.role not in {User.Role.COORDINATOR, User.Role.ADMINISTRATOR}:
            errors["coordinator"] = "The coordinator must be a coordinator or administrator."
        if self.status == self.Status.ACTIVE and self.intern_id:
            clash = Placement.objects.filter(intern_id=self.intern_id, status=self.Status.ACTIVE)
            if self.pk:
                clash = clash.exclude(pk=self.pk)
            if clash.exists():
                errors["status"] = "This intern already has an active placement."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.intern} at {self.organization}"
