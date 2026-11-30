from datetime import time
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from attendance.services import calculate_rendered_hours


class RenderedHoursTests(SimpleTestCase):
    def test_full_workday_is_nine_hours(self):
        self.assertEqual(calculate_rendered_hours(time(8, 0), time(17, 0)), Decimal("9.00"))

    def test_half_hour_is_kept(self):
        self.assertEqual(calculate_rendered_hours(time(8, 0), time(12, 30)), Decimal("4.50"))

    def test_one_minute_rounds_to_two_hundredths(self):
        self.assertEqual(calculate_rendered_hours(time(8, 0), time(8, 1)), Decimal("0.02"))

    def test_twelve_hours_is_allowed(self):
        self.assertEqual(calculate_rendered_hours(time(6, 0), time(18, 0)), Decimal("12.00"))

    def test_time_out_before_time_in_is_rejected(self):
        with self.assertRaises(ValidationError):
            calculate_rendered_hours(time(17, 0), time(8, 0))

    def test_more_than_twelve_hours_is_rejected(self):
        with self.assertRaises(ValidationError):
            calculate_rendered_hours(time(6, 0), time(18, 30))
