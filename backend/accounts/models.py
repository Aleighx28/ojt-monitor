from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.db import models


class UserManager(DjangoUserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", User.Role.ADMINISTRATOR)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMINISTRATOR = "administrator", "Administrator"
        COORDINATOR = "coordinator", "Coordinator"
        INTERN = "intern", "Intern"
        SUPERVISOR = "supervisor", "Company supervisor"

    role = models.CharField(max_length=20, choices=Role.choices)
    phone = models.CharField(max_length=40, blank=True)

    objects = UserManager()

    @property
    def display_name(self):
        name = self.get_full_name().strip()
        return name or self.username

    def __str__(self):
        return f"{self.display_name} ({self.get_role_display()})"


class InternProfile(models.Model):
    class YearLevel(models.TextChoices):
        FIRST = "1", "1st year"
        SECOND = "2", "2nd year"
        THIRD = "3", "3rd year"
        FOURTH = "4", "4th year"
        FIFTH = "5", "5th year"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="intern_profile")
    student_id = models.CharField(max_length=40, unique=True)
    course = models.CharField(max_length=150)
    year_level = models.CharField(max_length=2, choices=YearLevel.choices)
    department = models.CharField(max_length=150, blank=True)
    required_hours = models.DecimalField(max_digits=7, decimal_places=2, default=486)
    phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["student_id"]

    def __str__(self):
        return f"{self.student_id} — {self.user.display_name}"


class SupervisorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="supervisor_profile")
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        related_name="supervisors",
    )
    position = models.CharField(max_length=120)
    phone = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["user__last_name", "user__first_name"]

    def __str__(self):
        return f"{self.user.display_name} — {self.organization.name}"
