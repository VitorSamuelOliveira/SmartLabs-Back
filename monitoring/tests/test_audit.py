from rest_framework import status
from rest_framework.test import APITestCase

from monitoring.models import AuditLog, SensorModel, User

from .helpers import make_sensor, make_user


class AuditTests(APITestCase):
    def setUp(self):
        self.admin = make_user("manager", role=User.Role.ADMIN)
        self.client.force_authenticate(self.admin)

    def test_create_is_recorded(self):
        self.client.post("/api/locations/", {"name": "Lab 1"}, format="json")

        entry = AuditLog.objects.get()
        self.assertEqual(entry.action, AuditLog.Action.CREATE)
        self.assertEqual(entry.model_name, "monitoring.Location")
        self.assertEqual(entry.user, self.admin)

    def test_delete_deactivates_and_is_recorded(self):
        sensor = make_sensor()
        microcontroller = sensor.microcontroller

        response = self.client.delete(f"/api/microcontrollers/{microcontroller.pk}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        microcontroller.refresh_from_db()
        self.assertFalse(microcontroller.is_active)
        self.assertTrue(
            AuditLog.objects.filter(
                action=AuditLog.Action.DEACTIVATE,
                model_name="monitoring.Microcontroller",
                object_id=str(microcontroller.pk),
            ).exists()
        )

    def test_updating_inactive_user_to_active_is_recorded(self):
        user = make_user("inactive-user")
        user.is_active = False
        user.save(update_fields=["is_active"])

        response = self.client.patch(
            f"/api/users/{user.pk}/",
            {"is_active": True},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertTrue(
            AuditLog.objects.filter(
                action=AuditLog.Action.ACTIVATE,
                model_name="monitoring.User",
                object_id=str(user.pk),
            ).exists()
        )

    def test_deleting_a_referenced_catalogue_entry_returns_conflict(self):
        sensor = make_sensor()

        response = self.client.delete(f"/api/sensor-models/{sensor.sensor_model_id}/")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(SensorModel.objects.filter(pk=sensor.sensor_model_id).exists())
        self.assertFalse(AuditLog.objects.exists())

    def test_audit_endpoint_filters_by_action(self):
        self.client.post("/api/locations/", {"name": "Lab 1"}, format="json")
        location_id = AuditLog.objects.get().object_id
        self.client.delete(f"/api/locations/{location_id}/")

        response = self.client.get("/api/audit-logs/", {"action": "DEACTIVATE"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["action"], "DEACTIVATE")

    def test_audit_endpoint_rejects_unknown_action(self):
        response = self.client.get("/api/audit-logs/", {"action": "EXPLODE"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
