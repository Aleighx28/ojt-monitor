from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Evaluation(models.Model):
    class Assessment(models.TextChoices):
        EXCELLENT = "excellent", "Excellent"
        VERY_SATISFACTORY = "very_satisfactory", "Very satisfactory"
        SATISFACTORY = "satisfactory", "Satisfactory"
        NEEDS_IMPROVEMENT = "needs_improvement", "Needs improvement"
        UNSATISFACTORY = "unsatisfactory", "Unsatisfactory"

    placement = models.ForeignKey("placements.Placement", on_delete=models.PROTECT, related_name="evaluations")
    supervisor = models.ForeignKey(
        "accounts.SupervisorProfile",
        on_delete=models.PROTECT,
        related_name="evaluations_given",
    )
    technical_skill = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    work_attitude = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    punctuality = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    communication = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    initiative = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    overall_rating = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("0.00"))
    comments = models.TextField()
    final_assessment = models.CharField(max_length=30, choices=Assessment.choices)
    is_final = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-submitted_at"]

    def compute_overall(self):
        scores = [
            self.technical_skill,
            self.work_attitude,
            self.punctuality,
            self.communication,
            self.initiative,
        ]
        average = sum(Decimal(score) for score in scores) / Decimal(len(scores))
        return average.quantize(Decimal("0.01"))

    def save(self, *args, **kwargs):
        self.overall_rating = self.compute_overall()
        super().save(*args, **kwargs)

    def __str__(self):
        kind = "final" if self.is_final else "progress"
        return f"{kind} evaluation for {self.placement.intern.student_id}"
