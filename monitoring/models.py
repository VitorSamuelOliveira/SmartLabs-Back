"""Database models for the monitoring API."""
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class User(AbstractUser):
    """API account. The role decides whether the user may modify data."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrator"
        USER = "USER", "User"

    role = models.CharField(max_length=5, choices=Role.choices, default=Role.USER)
    profile_photo = models.ImageField(upload_to="users/", blank=True, null=True)

    class Meta:
        db_table = "users"
        verbose_name = "user"
        verbose_name_plural = "users"


class Location(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "locations"
        ordering = ["name"]

    def __str__(self):
        return self.name


class HardwareModel(models.Model):
    """Common shape of the equipment and sensor catalogues."""

    name = models.CharField(max_length=100, unique=True)
    manufacturer = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        abstract = True
        ordering = ["name"]

    def __str__(self):
        return self.name


class EquipmentModel(HardwareModel):
    class Meta(HardwareModel.Meta):
        db_table = "equipment_models"


class SensorModel(HardwareModel):
    class Meta(HardwareModel.Meta):
        db_table = "sensor_models"


class Microcontroller(models.Model):
    equipment_model = models.ForeignKey(
        EquipmentModel, on_delete=models.PROTECT, related_name="microcontrollers"
    )
    location = models.ForeignKey(
        Location, on_delete=models.PROTECT, related_name="microcontrollers"
    )
    mac_address = models.CharField(max_length=17, unique=True)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    notes = models.TextField(blank=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "microcontrollers"
        ordering = ["id"]

    def __str__(self):
        return self.mac_address


class Sensor(models.Model):
    class Kind(models.TextChoices):
        TEMPERATURE = "TEMP", "Temperature"
        HUMIDITY = "HUMI", "Humidity"
        LUMINOSITY = "LUMI", "Luminosity"
        PASSAGE_COUNT = "PASS", "Passage count"

    class Unit(models.TextChoices):
        CELSIUS = "C", "Degrees Celsius"
        PERCENT = "%", "Percent"
        LUX = "LUX", "Lux"
        COUNT = "UNIT", "Units"

    # Every kind of sensor measures in exactly one unit.
    UNIT_FOR_KIND = {
        Kind.TEMPERATURE: Unit.CELSIUS,
        Kind.HUMIDITY: Unit.PERCENT,
        Kind.LUMINOSITY: Unit.LUX,
        Kind.PASSAGE_COUNT: Unit.COUNT,
    }

    sensor_model = models.ForeignKey(
        SensorModel, on_delete=models.PROTECT, related_name="sensors"
    )
    microcontroller = models.ForeignKey(
        Microcontroller, on_delete=models.PROTECT, related_name="sensors"
    )
    kind = models.CharField(max_length=4, choices=Kind.choices)
    unit = models.CharField(max_length=4, choices=Unit.choices)
    is_active = models.BooleanField(default=True)
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sensors"
        ordering = ["id"]

    def __str__(self):
        return f"{self.get_kind_display()} #{self.pk}"


class Reading(models.Model):
    sensor = models.ForeignKey(Sensor, on_delete=models.PROTECT, related_name="readings")
    value = models.DecimalField(max_digits=12, decimal_places=4)
    measured_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "readings"
        ordering = ["-measured_at"]
        indexes = [
            models.Index(fields=["sensor", "measured_at"], name="reading_sensor_time_idx"),
        ]

    def __str__(self):
        return f"sensor {self.sensor_id}: {self.value} at {self.measured_at}"


class MaintenanceRecord(models.Model):
    sensor = models.ForeignKey(
        Sensor, on_delete=models.PROTECT, related_name="maintenance_records"
    )
    performed_at = models.DateTimeField(db_index=True)
    description = models.TextField()
    technician = models.CharField(max_length=150)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "maintenance_records"
        ordering = ["-performed_at"]
        verbose_name = "maintenance record"
        verbose_name_plural = "maintenance records"
        indexes = [
            models.Index(fields=["sensor", "performed_at"], name="maint_sensor_date_idx"),
        ]

    def __str__(self):
        return f"sensor {self.sensor_id} - {self.performed_at:%Y-%m-%d} - {self.technician}"


class AuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = "CREATE", "Created"
        UPDATE = "UPDATE", "Updated"
        DELETE = "DELETE", "Deleted"
        ACTIVATE = "ACTIVATE", "Activated"
        DEACTIVATE = "DEACTIVATE", "Deactivated"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=20, choices=Action.choices)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=100)
    object_repr = models.CharField(max_length=255, blank=True)
    changes = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    request_method = models.CharField(max_length=10, blank=True)
    request_path = models.CharField(max_length=500, blank=True)

    class Meta:
        db_table = "audit_logs"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["user", "timestamp"], name="audit_user_time_idx"),
            models.Index(fields=["model_name", "object_id"], name="audit_object_idx"),
            models.Index(fields=["action", "timestamp"], name="audit_action_time_idx"),
        ]

    def __str__(self):
        return f"{self.action} {self.model_name} #{self.object_id} at {self.timestamp}"
