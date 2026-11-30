from datetime import time
from decimal import Decimal

from django.test import TestCase

from testsupport import build_scenario, client_for, weekdays_from


class AttendanceApiTests(TestCase):
    def setUp(self):
        self.data = build_scenario()
        self.day = weekdays_from(self.data["placement"].start_date, 2)

    def test_intern_submission_stores_calculated_hours(self):
        response = client_for(self.data["intern_user"]).post(
            "/api/attendance/",
            {"date": self.day[0].isoformat(), "time_in": "08:00:00", "time_out": "16:00:00", "remarks": "Orientation"},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["hours"], "8.00")
        self.assertEqual(response.data["status"], "pending")

    def test_only_paired_coordinates_are_accepted(self):
        client = client_for(self.data["intern_user"])
        missing = client.post(
            "/api/attendance/",
            {
                "date": self.day[0].isoformat(),
                "time_in": "08:00:00",
                "time_out": "12:00:00",
                "latitude": "14.599500",
            },
            format="json",
        )
        self.assertEqual(missing.status_code, 400)
        saved = client.post(
            "/api/attendance/",
            {
                "date": self.day[0].isoformat(),
                "time_in": "08:00:00",
                "time_out": "12:00:00",
                "latitude": "14.599500",
                "longitude": "120.984200",
            },
            format="json",
        )
        self.assertEqual(saved.status_code, 201, saved.data)
        self.assertEqual(saved.data["latitude"], "14.599500")

    def test_validation_permissions_and_hour_totals(self):
        intern = client_for(self.data["intern_user"])
        created = intern.post(
            "/api/attendance/",
            {"date": self.day[0].isoformat(), "time_in": "08:00:00", "time_out": "16:00:00"},
            format="json",
        )
        record_id = created.data["id"]
        own_decision = intern.post(f"/api/attendance/{record_id}/validate/", {"status": "approved"}, format="json")
        self.assertEqual(own_decision.status_code, 403)
        outsider = client_for(self.data["other_supervisor_user"]).post(
            f"/api/attendance/{record_id}/validate/",
            {"status": "approved"},
            format="json",
        )
        self.assertIn(outsider.status_code, (403, 404))
        approved = client_for(self.data["supervisor_user"]).post(
            f"/api/attendance/{record_id}/validate/",
            {"status": "approved", "remarks": "Hours match the daily report."},
            format="json",
        )
        self.assertEqual(approved.status_code, 200, approved.data)
        self.assertEqual(approved.data["status"], "approved")
        saved = intern.get(f"/api/attendance/{record_id}/")
        self.assertEqual(saved.data["supervisor_remarks"], "Hours match the daily report.")

        locked = intern.patch(f"/api/attendance/{record_id}/", {"time_out": "15:00:00"}, format="json")
        self.assertEqual(locked.status_code, 400)

        rejected = intern.post(
            "/api/attendance/",
            {"date": self.day[1].isoformat(), "time_in": "09:00:00", "time_out": "12:00:00"},
            format="json",
        )
        client_for(self.data["supervisor_user"]).post(
            f"/api/attendance/{rejected.data['id']}/validate/",
            {"status": "rejected", "remarks": "Time out was not confirmed."},
            format="json",
        )
        progress = intern.get(f"/api/placements/{self.data['placement'].id}/progress/")
        self.assertEqual(progress.status_code, 200)
        self.assertEqual(progress.data["validated_hours"], "8.00")
        self.assertEqual(progress.data["remaining_hours"], "478.00")
        self.assertEqual(Decimal(progress.data["required_hours"]), Decimal("486.00"))

    def test_intern_cannot_view_another_students_attendance(self):
        client_for(self.data["other_intern_user"]).post(
            "/api/attendance/",
            {"date": self.day[0].isoformat(), "time_in": time(8, 0).isoformat(), "time_out": "17:00:00"},
            format="json",
        )
        listing = client_for(self.data["intern_user"]).get("/api/attendance/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.data["count"], 0)

    def test_duplicate_day_is_rejected(self):
        client = client_for(self.data["intern_user"])
        payload = {"date": self.day[0].isoformat(), "time_in": "08:00:00", "time_out": "12:00:00"}
        self.assertEqual(client.post("/api/attendance/", payload, format="json").status_code, 201)
        self.assertEqual(client.post("/api/attendance/", payload, format="json").status_code, 400)
