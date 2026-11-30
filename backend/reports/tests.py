from django.test import TestCase

from testsupport import build_scenario, client_for


class ReportAccessTests(TestCase):
    def setUp(self):
        self.data = build_scenario()

    def test_monitoring_is_limited_to_coordinators(self):
        denied = client_for(self.data["intern_user"]).get("/api/reports/monitoring/")
        self.assertEqual(denied.status_code, 403)
        allowed = client_for(self.data["coordinator"]).get("/api/reports/monitoring/")
        self.assertEqual(allowed.status_code, 200, allowed.data)
        self.assertGreaterEqual(allowed.data["active_placements"], 2)
        names = [row["student"] for row in allowed.data["placements"]]
        self.assertIn("Ana Reyes", names)

    def test_missing_and_progress_reports_are_scoped(self):
        intern = client_for(self.data["intern_user"]).get("/api/reports/missing-submissions/")
        self.assertEqual(intern.status_code, 200)
        students = {row["student"] for row in intern.data["results"]}
        self.assertIn("Ana Reyes", students)
        self.assertNotIn("Ben Santos", students)
        progress = client_for(self.data["supervisor_user"]).get("/api/reports/progress/")
        self.assertEqual(progress.status_code, 200)
        self.assertEqual(progress.data["count"], 1)
        self.assertEqual(progress.data["results"][0]["student_id"], "2026-0001")

    def test_coordinator_dashboard_and_csv(self):
        self.assertTrue(self.client.login(username="coordinator", password="Pass@123"))
        page = self.client.get("/dashboard/")
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Ana Reyes")
        exported = self.client.get("/dashboard/progress.csv")
        self.assertEqual(exported.status_code, 200)
        self.assertIn("text/csv", exported["Content-Type"])
        self.assertIn(b"2026-0001", exported.content)

    def test_intern_dashboard_is_forbidden(self):
        self.assertTrue(self.client.login(username="intern", password="Pass@123"))
        page = self.client.get("/dashboard/")
        self.assertEqual(page.status_code, 403)
        self.assertContains(page, "mobile app", status_code=403)
