from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from monitoring.models import Location, Reading, Sensor

from .helpers import make_sensor, make_user


class OrderingTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(make_user("reader"))

    def test_locations_can_be_sorted_descending(self):
        for name in ("Alpha", "Charlie", "Bravo"):
            Location.objects.create(name=name)

        response = self.client.get("/api/locations/", {"ordering": "-name"})

        self.assertEqual(
            [item["name"] for item in response.data], ["Charlie", "Bravo", "Alpha"]
        )

    def test_unknown_field_is_rejected(self):
        response = self.client.get("/api/users/", {"ordering": "password"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("ordering", response.data)

    def test_sensors_sort_on_a_declared_column(self):
        make_sensor(kind=Sensor.Kind.HUMIDITY, unit=Sensor.Unit.PERCENT)
        make_sensor(kind=Sensor.Kind.TEMPERATURE, unit=Sensor.Unit.CELSIUS)

        response = self.client.get("/api/sensors/", {"ordering": "-kind"})

        self.assertEqual([item["kind"] for item in response.data], ["TEMP", "HUMI"])

    def test_readings_default_to_newest_first(self):
        sensor = make_sensor()
        now = timezone.now()
        for hours, value in ((3, 1), (1, 2), (2, 3)):
            Reading.objects.create(
                sensor=sensor, value=value, measured_at=now - timedelta(hours=hours)
            )

        response = self.client.get("/api/readings/")

        self.assertEqual([float(item["value"]) for item in response.data], [2.0, 3.0, 1.0])

    def test_readings_can_be_sorted_by_value(self):
        sensor = make_sensor()
        now = timezone.now()
        for value in (5, 1, 3):
            Reading.objects.create(sensor=sensor, value=value, measured_at=now)

        response = self.client.get("/api/readings/", {"ordering": "value"})

        self.assertEqual([float(item["value"]) for item in response.data], [1.0, 3.0, 5.0])

    def test_ordering_is_ignored_on_detail_routes(self):
        location = Location.objects.create(name="Alpha")

        response = self.client.get(f"/api/locations/{location.pk}/", {"ordering": "bogus"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
