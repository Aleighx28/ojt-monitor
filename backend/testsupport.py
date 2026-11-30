from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import InternProfile, SupervisorProfile, User
from organizations.models import Organization, OrganizationSite
from placements.models import Placement


def create_user(username, role, password="Pass@123", **extra):
    return User.objects.create_user(
        username=username,
        password=password,
        role=role,
        first_name=extra.get("first_name", "Test"),
        last_name=extra.get("last_name", "User"),
        email=extra.get("email", f"{username}@example.com"),
    )


def build_scenario():
    coordinator = create_user("coordinator", User.Role.COORDINATOR, first_name="Liza", last_name="Cruz")
    organization = Organization.objects.create(
        name="Northwind Studio",
        industry="Software",
        address="1 Harbor Road",
        contact_person="Liza Cruz",
        contact_email="hr@northwind.test",
        contact_phone="09170000000",
        is_approved=True,
    )
    other_organization = Organization.objects.create(
        name="Southwind Foods",
        address="2 Market Street",
        contact_person="Jose Ramos",
        contact_email="hr@southwind.test",
        contact_phone="09171111111",
        is_approved=True,
    )
    unapproved = Organization.objects.create(
        name="Pending Partners",
        address="3 Side Street",
        contact_person="Pat Lee",
        contact_email="pat@pending.test",
        contact_phone="09172222222",
        is_approved=False,
    )
    site = OrganizationSite.objects.create(organization=organization, name="Main office", address="1 Harbor Road")
    supervisor_user = create_user("supervisor", User.Role.SUPERVISOR, first_name="Maria", last_name="Santos")
    supervisor = SupervisorProfile.objects.create(
        user=supervisor_user,
        organization=organization,
        position="Internship supervisor",
    )
    other_supervisor_user = create_user("other-supervisor", User.Role.SUPERVISOR, first_name="Jose", last_name="Ramos")
    other_supervisor = SupervisorProfile.objects.create(
        user=other_supervisor_user,
        organization=other_organization,
        position="Plant supervisor",
    )
    intern_user = create_user("intern", User.Role.INTERN, first_name="Ana", last_name="Reyes")
    intern = InternProfile.objects.create(
        user=intern_user,
        student_id="2026-0001",
        course="BS Information Technology",
        year_level="4",
        required_hours=Decimal("486.00"),
    )
    other_intern_user = create_user("intern2", User.Role.INTERN, first_name="Ben", last_name="Santos")
    other_intern = InternProfile.objects.create(
        user=other_intern_user,
        student_id="2026-0002",
        course="BS Business Administration",
        year_level="3",
        required_hours=Decimal("300.00"),
    )
    today = timezone.localdate()
    placement = Placement.objects.create(
        intern=intern,
        organization=organization,
        site=site,
        supervisor=supervisor,
        coordinator=coordinator,
        start_date=today - timedelta(days=21),
        end_date=today + timedelta(days=80),
        required_hours=Decimal("486.00"),
        status=Placement.Status.ACTIVE,
    )
    other_placement = Placement.objects.create(
        intern=other_intern,
        organization=other_organization,
        supervisor=other_supervisor,
        coordinator=coordinator,
        start_date=today - timedelta(days=21),
        end_date=today + timedelta(days=80),
        required_hours=Decimal("300.00"),
        status=Placement.Status.ACTIVE,
    )
    return {
        "coordinator": coordinator,
        "organization": organization,
        "other_organization": other_organization,
        "unapproved": unapproved,
        "site": site,
        "supervisor_user": supervisor_user,
        "supervisor": supervisor,
        "other_supervisor_user": other_supervisor_user,
        "other_supervisor": other_supervisor,
        "intern_user": intern_user,
        "intern": intern,
        "other_intern_user": other_intern_user,
        "other_intern": other_intern,
        "placement": placement,
        "other_placement": other_placement,
        "today": today,
    }


def client_for(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def weekdays_from(start, count):
    days = []
    cursor = start
    while len(days) < count:
        if cursor.weekday() < 5:
            days.append(cursor)
        cursor += timedelta(days=1)
    return days
