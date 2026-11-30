from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accomplishments.models import Accomplishment
from accounts.models import InternProfile, SupervisorProfile, User
from attendance.models import Attendance
from evaluations.models import Evaluation
from organizations.models import Organization, OrganizationSite
from placements.models import Placement


def recent_weekdays(count, end):
    days = []
    cursor = end
    while len(days) < count:
        if cursor.weekday() < 5:
            days.append(cursor)
        cursor -= timedelta(days=1)
    return list(reversed(days))


class Command(BaseCommand):
    help = "Load demonstration companies, interns, attendance, accomplishments, and an evaluation."

    @transaction.atomic
    def handle(self, *args, **options):
        coordinator = self._user(
            "coordinator",
            "Coord@12345",
            User.Role.COORDINATOR,
            "Liza",
            "Cruz",
            "coordinator@ojt.local",
            is_staff=True,
        )
        self._user(
            "admin",
            "Admin@12345",
            User.Role.ADMINISTRATOR,
            "System",
            "Administrator",
            "admin@ojt.local",
            is_staff=True,
            is_superuser=True,
        )
        self._grant_coordinator(coordinator)

        northwind = self._organization(
            "Northwind Studio",
            "Software services",
            "Unit 1204, Harbor Tower, Quezon City",
            "Helen Garcia",
            "hr@northwind.example",
            "0280011200",
        )
        luntian = self._organization(
            "Luntian Agri Supplies",
            "Agriculture",
            "National Road, Calamba, Laguna",
            "Pedro Ramos",
            "hr@luntian.example",
            "0490013344",
        )
        north_site, _ = OrganizationSite.objects.update_or_create(
            organization=northwind,
            name="Quezon City office",
            defaults={"address": "Unit 1204, Harbor Tower, Quezon City", "latitude": "14.609100", "longitude": "121.022300"},
        )
        OrganizationSite.objects.update_or_create(
            organization=luntian,
            name="Laguna plant",
            defaults={"address": "National Road, Calamba, Laguna", "latitude": "14.211700", "longitude": "121.165200"},
        )

        maria = self._supervisor("supervisor.maria", "Maria", "Santos", northwind, "HR supervisor", "09171230001")
        jose = self._supervisor("supervisor.jose", "Jose", "Cruz", luntian, "Plant supervisor", "09171230002")
        ana = self._intern("intern.ana", "Ana", "Reyes", "2026-0142", "BS Information Technology", "4", "486.00", "09181230001")
        ben = self._intern("intern.ben", "Ben", "Santos", "2026-0188", "BS Business Administration", "3", "300.00", "09181230002")
        cara = self._intern("intern.cara", "Cara", "Lim", "2026-0210", "BS Computer Science", "4", "486.00", "09181230003")

        today = timezone.localdate()
        start = today - timedelta(days=21)
        end = today + timedelta(days=70)
        ana_placement = self._placement(ana, northwind, north_site, maria, coordinator, start, end, "486.00", Placement.Status.ACTIVE)
        ben_placement = self._placement(ben, luntian, None, jose, coordinator, start, end, "300.00", Placement.Status.ACTIVE)
        self._placement(cara, northwind, north_site, maria, coordinator, today + timedelta(days=7), today + timedelta(days=90), "486.00", Placement.Status.PENDING)
        Attendance.objects.filter(placement__in=[ana_placement, ben_placement]).delete()
        Accomplishment.objects.filter(placement__in=[ana_placement, ben_placement]).delete()

        days = recent_weekdays(4, today)
        for day in days[:-1]:
            self._attendance(ana_placement, day, time(8, 0), time(16, 0), Attendance.Status.APPROVED, maria.user, "14.609110", "121.022310")
            self._accomplishment(
                ana_placement,
                day,
                "Updated the inquiry log and shadowed a client call.",
                "The team reviews each log before the end of the shift.",
                Accomplishment.Status.APPROVED,
                maria.user,
            )
        self._attendance(ana_placement, days[-1], time(8, 15), time(16, 5), Attendance.Status.PENDING, None, "14.609080", "121.022280")
        self._accomplishment(
            ana_placement,
            days[-1],
            "Prepared the weekly client summary and filed supporting notes.",
            "I still need the supervisor to confirm the summary format.",
            Accomplishment.Status.PENDING,
            None,
        )
        for day in days[-2:]:
            self._attendance(ben_placement, day, time(9, 0), time(17, 0), Attendance.Status.APPROVED, jose.user, None, None)

        Evaluation.objects.update_or_create(
            placement=ben_placement,
            is_final=True,
            defaults={
                "supervisor": jose,
                "technical_skill": 4,
                "work_attitude": 5,
                "punctuality": 4,
                "communication": 4,
                "initiative": 3,
                "comments": "Reliable on the production floor and clear when asking for help.",
                "final_assessment": Evaluation.Assessment.VERY_SATISFACTORY,
            },
        )

        self.stdout.write(self.style.SUCCESS("Demo records are ready."))
        self.stdout.write("Dashboard: http://127.0.0.1:8000/dashboard/    admin / Admin@12345    coordinator / Coord@12345")
        self.stdout.write("Mobile intern: intern.ana / Intern@12345    intern.ben / Intern@12345    intern.cara / Intern@12345")
        self.stdout.write("Mobile supervisor: supervisor.maria / Super@12345    supervisor.jose / Super@12345")

    def _user(self, username, password, role, first_name, last_name, email, is_staff=False, is_superuser=False):
        user, _ = User.objects.get_or_create(username=username, defaults={"role": role, "email": email})
        user.role = role
        user.email = email
        user.first_name = first_name
        user.last_name = last_name
        user.is_staff = is_staff
        user.is_superuser = is_superuser
        user.is_active = True
        user.set_password(password)
        user.save()
        return user

    def _grant_coordinator(self, user):
        group, _ = Group.objects.get_or_create(name="Coordinator")
        group.permissions.set(
            Permission.objects.filter(
                content_type__app_label__in=[
                    "accounts",
                    "organizations",
                    "placements",
                    "attendance",
                    "accomplishments",
                    "evaluations",
                ]
            )
        )
        user.groups.add(group)

    def _organization(self, name, industry, address, contact_person, email, phone):
        organization, _ = Organization.objects.update_or_create(
            name=name,
            defaults={
                "industry": industry,
                "description": f"Approved partner organization for student internship at {name}.",
                "address": address,
                "contact_person": contact_person,
                "contact_email": email,
                "contact_phone": phone,
                "is_approved": True,
            },
        )
        return organization

    def _supervisor(self, username, first_name, last_name, organization, position, phone):
        user = self._user(username, "Super@12345", User.Role.SUPERVISOR, first_name, last_name, f"{username}@ojt.local")
        profile, _ = SupervisorProfile.objects.update_or_create(
            user=user,
            defaults={"organization": organization, "position": position, "phone": phone},
        )
        return profile

    def _intern(self, username, first_name, last_name, student_id, course, year_level, hours, phone):
        user = self._user(username, "Intern@12345", User.Role.INTERN, first_name, last_name, f"{username}@school.test")
        profile, _ = InternProfile.objects.update_or_create(
            user=user,
            defaults={
                "student_id": student_id,
                "course": course,
                "year_level": year_level,
                "required_hours": Decimal(hours),
                "phone": phone,
            },
        )
        return profile

    def _placement(self, intern, organization, site, supervisor, coordinator, start, end, hours, status):
        placement, _ = Placement.objects.update_or_create(
            intern=intern,
            organization=organization,
            defaults={
                "site": site,
                "supervisor": supervisor,
                "coordinator": coordinator,
                "start_date": start,
                "end_date": end,
                "required_hours": Decimal(hours),
                "status": status,
                "notes": "Demonstration placement.",
            },
        )
        return placement

    def _attendance(self, placement, day, time_in, time_out, status, validator, latitude, longitude):
        record, _ = Attendance.objects.update_or_create(
            placement=placement,
            date=day,
            defaults={
                "time_in": time_in,
                "time_out": time_out,
                "latitude": latitude,
                "longitude": longitude,
                "intern_remarks": "Filed from the mobile demonstration account.",
                "status": status,
                "validated_by": validator,
                "validated_at": timezone.now() if validator else None,
                "supervisor_remarks": "Confirmed with the department log." if validator else "",
            },
        )
        return record

    def _accomplishment(self, placement, day, activities, narrative, status, validator):
        Accomplishment.objects.update_or_create(
            placement=placement,
            date=day,
            defaults={
                "activities": activities,
                "narrative": narrative,
                "status": status,
                "validated_by": validator,
                "validated_at": timezone.now() if validator else None,
                "supervisor_remarks": "Accepted." if validator else "",
            },
        )
