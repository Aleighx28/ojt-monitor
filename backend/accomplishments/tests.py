from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from testsupport import build_scenario, client_for, weekdays_from


class AccomplishmentApiTests(TestCase):
    def setUp(self):
        self.data = build_scenario()
        self.day = weekdays_from(self.data["placement"].start_date, 1)[0]
        self.intern = client_for(self.data["intern_user"])

    def _create(self):
        return self.intern.post(
            "/api/accomplishments/",
            {
                "date": self.day.isoformat(),
                "activities": "Encoded client inquiry records and shadowed a support call.",
                "narrative": "I learned how the team files a daily accomplishment.",
            },
            format="json",
        )

    def test_attachment_types_and_supervisor_approval(self):
        created = self._create()
        self.assertEqual(created.status_code, 201, created.data)
        record_id = created.data["id"]
        uploaded = self.intern.post(
            f"/api/accomplishments/{record_id}/attachments/",
            {"file": SimpleUploadedFile("notes.pdf", b"%PDF-1.4\n", content_type="application/pdf")},
            format="multipart",
        )
        self.assertEqual(uploaded.status_code, 201, uploaded.data)
        rejected = self.intern.post(
            f"/api/accomplishments/{record_id}/attachments/",
            {"file": SimpleUploadedFile("notes.exe", b"MZ", content_type="application/octet-stream")},
            format="multipart",
        )
        self.assertEqual(rejected.status_code, 400)

        intern_decision = self.intern.post(
            f"/api/accomplishments/{record_id}/validate/",
            {"status": "approved"},
            format="json",
        )
        self.assertEqual(intern_decision.status_code, 403)
        approved = client_for(self.data["supervisor_user"]).post(
            f"/api/accomplishments/{record_id}/validate/",
            {"status": "approved", "remarks": "Activities match the attendance log."},
            format="json",
        )
        self.assertEqual(approved.status_code, 200, approved.data)
        self.assertEqual(len(approved.data["attachments"]), 1)
        saved = self.intern.get(f"/api/accomplishments/{record_id}/")
        self.assertEqual(saved.data["supervisor_remarks"], "Activities match the attendance log.")
        blocked = self.intern.post(
            f"/api/accomplishments/{record_id}/attachments/",
            {"file": SimpleUploadedFile("extra.pdf", b"%PDF-1.4\n", content_type="application/pdf")},
            format="multipart",
        )
        self.assertEqual(blocked.status_code, 400)
