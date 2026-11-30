from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from attendance.services import calculate_rendered_hours


class Attendance(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    placement = models.ForeignKey("placements.Placement", on_delete=models.PROTECT, related_name="attendance_records")
    date = models.DateField()
    time_in = models.TimeField()
    time_out = models.TimeField()
    hours = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text="Supportive context only. Not proof of attendance.",
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text="Supportive context only. Not proof of attendance.",
    )
    location_accuracy = models.FloatField(null=True, blank=True, help_text="Reported accuracy in meters, if the device provided it.")
    intern_remarks = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    supervisor_remarks = models.TextField(blank=True)
    validated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="validated_attendance",
    )
    validated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["placement", "date"], name="unique_attendance_per_placement_date"),
        ]

    def clean(self):
        if self.time_in and self.time_out:
            self.hours = calculate_rendered_hours(self.time_in, self.time_out)
        if (self.latitude is None) != (self.longitude is None):
            raise ValidationError("Latitude and longitude must both be set when a location is captured.")

    def save(self, *args, **kwargs):
        if self.time_in and self.time_out:
            self.hours = calculate_rendered_hours(self.time_in, self.time_out)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.placement.intern.student_id} {self.date} ({self.status})"
