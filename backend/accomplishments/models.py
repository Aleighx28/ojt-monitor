from django.conf import settings
from django.db import models


def accomplishment_upload_path(instance, filename):
    return f"accomplishments/{instance.accomplishment.placement_id}/{filename}"


class Accomplishment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    placement = models.ForeignKey("placements.Placement", on_delete=models.PROTECT, related_name="accomplishments")
    date = models.DateField()
    activities = models.TextField()
    narrative = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    supervisor_remarks = models.TextField(blank=True)
    validated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="validated_accomplishments",
    )
    validated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["placement", "date"], name="unique_accomplishment_per_placement_date"),
        ]

    def __str__(self):
        return f"{self.placement.intern.student_id} {self.date} report"


class Attachment(models.Model):
    accomplishment = models.ForeignKey(Accomplishment, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to=accomplishment_upload_path, max_length=500)
    original_name = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.original_name
