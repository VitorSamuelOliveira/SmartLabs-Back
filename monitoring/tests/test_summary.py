from rest_framework import status
from rest_framework.test import APITestCase

from monitoring.models import Reading

from .helpers import days_ago, make_sensor, make_user


class SensorSummaryTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(make_user("reader"))
        self.sensor = make_sensor()
        self.url = f"/api/sensors/{self.sensor.pk}/summary/"

    def _add_reading(self, value, days):
        Reading.objects.create(sensor=self.sensor, value=value, measured_at=days_ago(days))

    def test_computes_count_min_max_and_average(self):
        for value, days in ((10, 3), (20, 2), (30, 1)):
            self._add_reading(value, days)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["reading_count"], 3)
        self.assertEqual(response.data["min_value"], 10.0)
        self.assertEqual(response.data["max_value"], 30.0)
        self.assertEqual(response.data["avg_value"], 20.0)
        self.assertEqual(response.data["kind"], "TEMP")

    def test_empty_period_returns_nulls(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["reading_count"], 0)
        self.assertIsNone(response.data["min_value"])
        self.assertIsNone(response.data["avg_value"])

    def test_period_limits_the_readings(self):
        self._add_reading(10, 10)
        self._add_reading(50, 1)
        date_from = days_ago(3).date().isoformat()

        response = self.client.get(self.url, {"date_from": date_from})

        self.assertEqual(response.data["reading_count"], 1)
        self.assertEqual(response.data["max_value"], 50.0)

    def test_reversed_period_is_rejected(self):
        response = self.client.get(
            self.url, {"date_from": "2026-10-10", "date_to": "2026-10-01"}
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("date_to", response.data)

    def test_unknown_sensor_returns_404(self):
        response = self.client.get("/api/sensors/999999/summary/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
