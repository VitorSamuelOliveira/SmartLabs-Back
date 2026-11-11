from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from monitoring.models import MaintenanceRecord, User

from .helpers import make_sensor, make_user

URL = "/api/maintenance-records/"


class MaintenanceRecordTests(APITestCase):
    def setUp(self):
        self.admin = make_user("manager", role=User.Role.ADMIN)
        self.client.force_authenticate(self.admin)
        self.sensor = make_sensor()
        self.payload = {
            "sensor": self.sensor.pk,
            "performed_at": (timezone.now() - timedelta(hours=2)).isoformat(),
            "description": "Replaced the sensor.",
            "technician": "Ana Silva",
        }

    def test_create(self):
        response = self.client.post(URL, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["technician"], "Ana Silva")
        self.assertEqual(response.data["location_name"], "Lab 1")

    def test_future_date_is_rejected(self):
        self.payload["performed_at"] = (timezone.now() + timedelta(days=1)).isoformat()

        response = self.client.post(URL, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("performed_at", response.data)

    def test_blank_description_is_rejected(self):
        self.payload["description"] = "   "

        response = self.client.post(URL, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("description", response.data)

    def test_filters_by_sensor_and_technician(self):
        other_sensor = make_sensor(mac="AA:BB:CC:DD:EE:02", location_name="Lab 2")
        now = timezone.now()
        MaintenanceRecord.objects.create(
            sensor=self.sensor, performed_at=now, description="a", technician="Ana"
        )
        MaintenanceRecord.objects.create(
            sensor=other_sensor, performed_at=now, description="b", technician="Bruno"
        )

        by_sensor = self.client.get(URL, {"sensor": other_sensor.pk})
        by_technician = self.client.get(URL, {"technician": "ana"})

        self.assertEqual([r["technician"] for r in by_sensor.data], ["Bruno"])
        self.assertEqual([r["technician"] for r in by_technician.data], ["Ana"])

    def test_filters_by_date_range(self):
        now = timezone.now()
        for days, label in ((10, "old"), (1, "recent")):
            MaintenanceRecord.objects.create(
                sensor=self.sensor,
                performed_at=now - timedelta(days=days),
                description=label,
                technician="Ana",
            )

        response = self.client.get(
            URL, {"date_from": (now - timedelta(days=3)).date().isoformat()}
        )

        self.assertEqual([r["description"] for r in response.data], ["recent"])

    def test_non_numeric_sensor_filter_is_rejected(self):
        response = self.client.get(URL, {"sensor": "abc"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
