"""Factories shared by the test modules."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from monitoring.models import (
    EquipmentModel,
    Location,
    Microcontroller,
    Sensor,
    SensorModel,
)

User = get_user_model()


def make_user(username, role=User.Role.USER, is_superuser=False):
    return User.objects.create_user(
        username=username,
        password="test-pass-123",
        role=role,
        is_superuser=is_superuser,
        is_staff=is_superuser,
    )


def make_sensor(
    *,
    kind=Sensor.Kind.TEMPERATURE,
    unit=Sensor.Unit.CELSIUS,
    mac="AA:BB:CC:DD:EE:01",
    location_name="Lab 1",
    is_active=True,
):
    """Create a sensor together with everything it depends on."""
    location, _ = Location.objects.get_or_create(name=location_name)
    equipment_model, _ = EquipmentModel.objects.get_or_create(name="ESP32")
    sensor_model, _ = SensorModel.objects.get_or_create(name="DHT22")
    microcontroller, _ = Microcontroller.objects.get_or_create(
        mac_address=mac,
        defaults={
            "equipment_model": equipment_model,
            "location": location,
            "latitude": -23.55,
            "longitude": -46.63,
        },
    )
    return Sensor.objects.create(
        sensor_model=sensor_model,
        microcontroller=microcontroller,
        kind=kind,
        unit=unit,
        is_active=is_active,
    )


def days_ago(days):
    return timezone.now() - timedelta(days=days)
