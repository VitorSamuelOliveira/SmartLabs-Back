from rest_framework import status
from rest_framework.test import APITestCase

from monitoring.models import Location, User

from .helpers import make_user

URL = "/api/locations/"


class PermissionTests(APITestCase):
    def test_anonymous_requests_are_rejected(self):
        response = self.client.get(URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_regular_user_can_read_but_not_write(self):
        self.client.force_authenticate(make_user("reader", role=User.Role.USER))

        self.assertEqual(self.client.get(URL).status_code, status.HTTP_200_OK)

        response = self.client.post(URL, {"name": "Lab 1"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Location.objects.exists())

    def test_admin_role_can_write(self):
        self.client.force_authenticate(make_user("manager", role=User.Role.ADMIN))

        response = self.client.post(URL, {"name": "Lab 1"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Location.objects.filter(name="Lab 1").exists())

    def test_superuser_can_write(self):
        self.client.force_authenticate(make_user("root", is_superuser=True))

        response = self.client.post(URL, {"name": "Lab 2"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
