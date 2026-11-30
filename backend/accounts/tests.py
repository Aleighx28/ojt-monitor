from django.test import TestCase
from rest_framework.test import APIClient

from testsupport import build_scenario, client_for


class AccessTests(TestCase):
    def setUp(self):
        self.data = build_scenario()

    def test_anonymous_requests_are_rejected(self):
        response = APIClient().get("/api/auth/me/")
        self.assertEqual(response.status_code, 401)

    def test_token_login_returns_role(self):
        response = APIClient().post(
            "/api/auth/token/",
            {"username": "intern", "password": "Pass@123"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["role"], "intern")
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        me = client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["intern_profile"]["student_id"], "2026-0001")
        self.assertIsNone(me.data["supervisor_profile"])

    def test_logout_revokes_refresh_token(self):
        client = APIClient()
        login = client.post(
            "/api/auth/token/",
            {"username": "intern", "password": "Pass@123"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        payload = {"refresh": login.data["refresh"]}
        self.assertEqual(client.post("/api/auth/token/refresh/", payload).status_code, 200)
        self.assertEqual(client.post("/api/auth/logout/", payload).status_code, 200)
        self.assertEqual(client.post("/api/auth/token/refresh/", payload).status_code, 401)

    def test_intern_cannot_create_an_organization(self):
        response = client_for(self.data["intern_user"]).post(
            "/api/organizations/",
            {
                "name": "Blocked Co",
                "address": "9 Lane",
                "contact_person": "Ana",
                "contact_email": "ana@blocked.test",
                "contact_phone": "09170000001",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_coordinator_can_create_an_approved_organization_and_intern(self):
        client = client_for(self.data["coordinator"])
        organization = client.post(
            "/api/organizations/",
            {
                "name": "Harbor Analytics",
                "industry": "Research",
                "address": "8 Pier",
                "contact_person": "Liza Cruz",
                "contact_email": "liza@harbor.test",
                "contact_phone": "09173333333",
                "is_approved": True,
            },
            format="json",
        )
        self.assertEqual(organization.status_code, 201, organization.data)
        intern = client.post(
            "/api/interns/",
            {
                "username": "intern.cara",
                "password": "Practice#2026",
                "first_name": "Cara",
                "last_name": "Lim",
                "email": "cara@school.test",
                "student_id": "2026-0003",
                "course": "BS Computer Science",
                "year_level": "4",
                "required_hours": "486.00",
            },
            format="json",
        )
        self.assertEqual(intern.status_code, 201, intern.data)
        self.assertEqual(intern.data["student_id"], "2026-0003")
