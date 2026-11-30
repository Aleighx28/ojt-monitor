from django.test import TestCase

from testsupport import build_scenario, client_for


class EvaluationApiTests(TestCase):
    def setUp(self):
        self.data = build_scenario()

    def _payload(self, **overrides):
        payload = {
            "placement": self.data["placement"].id,
            "technical_skill": 5,
            "work_attitude": 4,
            "punctuality": 5,
            "communication": 4,
            "initiative": 2,
            "comments": "Careful with daily reports and receptive to feedback.",
            "final_assessment": "very_satisfactory",
            "is_final": True,
        }
        payload.update(overrides)
        return payload

    def test_supervisor_rating_is_averaged_and_stored(self):
        response = client_for(self.data["supervisor_user"]).post("/api/evaluations/", self._payload(), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["overall_rating"], "4.00")
        self.assertEqual(response.data["supervisor"], self.data["supervisor"].id)
        second = client_for(self.data["supervisor_user"]).post("/api/evaluations/", self._payload(), format="json")
        self.assertEqual(second.status_code, 400)

    def test_intern_and_unassigned_supervisor_cannot_evaluate(self):
        intern = client_for(self.data["intern_user"]).post("/api/evaluations/", self._payload(), format="json")
        self.assertEqual(intern.status_code, 403)
        outsider = client_for(self.data["other_supervisor_user"]).post("/api/evaluations/", self._payload(), format="json")
        self.assertEqual(outsider.status_code, 400)
