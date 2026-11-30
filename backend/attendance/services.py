from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.core.exceptions import ValidationError


def calculate_rendered_hours(time_in, time_out):
    """Return same-day rendered hours. Time out must be later than time in."""
    if time_in is None or time_out is None:
        raise ValidationError("Time in and time out are both required.")
    elapsed = datetime.combine(date.min, time_out) - datetime.combine(date.min, time_in)
    seconds = elapsed.total_seconds()
    if seconds <= 0:
        raise ValidationError("Time out must be later than time in on the same day.")
    hours = (Decimal(str(seconds)) / Decimal("3600")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    maximum = Decimal(str(settings.MAX_DAILY_HOURS))
    if hours > maximum:
        raise ValidationError(f"Rendered hours cannot exceed {maximum} in a single day.")
    return hours
