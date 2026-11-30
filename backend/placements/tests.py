from decimal import Decimal

from django.test import TestCase

from accounts.models import InternProfile, User
from testsupport import build_scenario, client_for, create_user


class PlacementRuleTests(TestCase):
    def setUp(self):
        self.data = build_scenario()
        self.client = client_for(self.data["coordinator"])
        self.extra = create_user("intern3", User.Role.INTERN, first_name="Cara", last_name="Lim")
        self.extra_profile = InternProfile.objects.create(
            user=self.extra,
            student_id="2026-0003",
            course="BS Computer Science",
            year_level="4",
            required_hours=Decimal("486.00"),
        )

    def _payload(self, **overrides):
        payload = {
            "intern": self.extra_profile.id,
            "organization": self.data["organization"].id,
            "site": self.data["site"].id,
            "supervisor": self.data["supervisor"].id,
            "start_date": self.data["placement"].start_date.isoformat(),
            "end_date": self.data["placement"].end_date.isoformat(),
            "status": "active",
        }
        payload.update(overrides)
        return payload

    def test_supervisor_must_belong_to_the_organization(self):
        response = self.client.post(
            "/api/placements/",
            self._payload(supervisor=self.data["other_supervisor"].id),
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn("supervisor", response.data)

    def test_unapproved_organization_cannot_receive_a_student(self):
        response = self.client.post(
            "/api/placements/",
            self._payload(organization=self.data["unapproved"].id, site=None, supervisor=self.data["supervisor"].id),
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)

    def test_second_active_placement_is_rejected(self):
        response = self.client.post(
            "/api/placements/",
            self._payload(intern=self.data["intern"].id),
            format="json",
        )
        self.assertEqual(response.status_code, 400, response.data)

    def test_valid_placement_copies_required_hours(self):
        response = self.client.post("/api/placements/", self._payload(), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["required_hours"], "486.00")
        self.assertEqual(response.data["validated_hours"], "0.00")
        self.assertEqual(response.data["remaining_hours"], "486.00")
