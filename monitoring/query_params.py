"""Small helpers that read and validate query-string parameters."""
from rest_framework.exceptions import ValidationError
from django.utils.dateparse import parse_date


def read_bool(params, name):
    """Return True/False for `?name=true|false`, or None when absent."""
    raw = params.get(name)
    if raw is None:
        return None
    value = raw.strip().lower()
    if value not in ("true", "false"):
        raise ValidationError({name: "Provide true or false."})
    return value == "true"


def read_int(params, name):
    """Return the parameter as an int, or None when absent or empty."""
    raw = params.get(name)
    if not raw:
        return None
    if not raw.isdigit():
        raise ValidationError({name: "Provide a numeric identifier."})
    return int(raw)


def read_date(params, name):
    """Return the parameter as a date (YYYY-MM-DD), or None when absent."""
    raw = params.get(name)
    if not raw:
        return None
    parsed = None
    try:
        parsed = parse_date(raw)
    except ValueError:
        pass
    if parsed is None:
        raise ValidationError({name: "Use the YYYY-MM-DD format."})
    return parsed


def read_date_range(params, start_name="date_from", end_name="date_to"):
    """Return (start, end) dates, rejecting ranges that end before they start."""
    start = read_date(params, start_name)
    end = read_date(params, end_name)
    if start and end and start > end:
        raise ValidationError(
            {end_name: "The end date must be on or after the start date."}
        )
    return start, end


class ActiveFilterMixin:
    """Adds the optional `?is_active=true|false` filter to a viewset."""

    def get_queryset(self):
        queryset = super().get_queryset()
        is_active = read_bool(self.request.query_params, "is_active")
        if is_active is None:
            return queryset
        return queryset.filter(is_active=is_active)


class SensorScopeFilterMixin:
    """Adds `?sensor=<id>` and `?location=<id>` filters for sensor-owned records."""

    location_lookup = "sensor__microcontroller__location_id"

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params

        sensor_id = read_int(params, "sensor")
        if sensor_id is not None:
            queryset = queryset.filter(sensor_id=sensor_id)

        location_id = read_int(params, "location")
        if location_id is not None:
            queryset = queryset.filter(**{self.location_lookup: location_id})

        return queryset


class DateRangeFilterMixin:
    """
    Adds `?date_from=` and `?date_to=` (inclusive, by calendar day) on the
    datetime column named by `date_field`.

    Uses explicit datetime boundaries (start of day / end of day in UTC)
    to avoid MySQL CONVERT_TZ which requires timezone tables.
    """

    date_field = None

    def get_queryset(self):
        queryset = super().get_queryset()
        start, end = read_date_range(self.request.query_params)

        if start:
            # Start of day in UTC: YYYY-MM-DD 00:00:00
            from datetime import datetime, timezone as dt_timezone
            start_dt = datetime.combine(start, datetime.min.time(), tzinfo=dt_timezone.utc)
            queryset = queryset.filter(**{f"{self.date_field}__gte": start_dt})
        if end:
            # End of day in UTC: YYYY-MM-DD 23:59:59.999999
            from datetime import datetime, time, timezone as dt_timezone
            end_dt = datetime.combine(end, time.max, tzinfo=dt_timezone.utc)
            queryset = queryset.filter(**{f"{self.date_field}__lte": end_dt})

        return queryset
