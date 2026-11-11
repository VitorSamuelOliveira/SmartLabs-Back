"""Request/response serializers."""
import re
from datetime import datetime, time

from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from rest_framework import serializers

from .models import (
    AuditLog,
    EquipmentModel,
    Location,
    MaintenanceRecord,
    Microcontroller,
    Reading,
    Sensor,
    SensorModel,
    User,
)

MAC_ADDRESS_PATTERN = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}")


class UniqueNameMixin:
    """
    Validates a `name` field: no blank values and no case-insensitive
    duplicates. Set `name_label` to the human-readable record type.
    """

    name_label = "record"

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError(f"The {self.name_label} name cannot be blank.")

        duplicates = self.Meta.model.objects.filter(name__iexact=name)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                f"A {self.name_label} with this name already exists."
            )

        return name


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,
        style={"input_type": "password"},
        help_text=(
            "Password (at least 8 characters). Write-only: it is never returned. "
            "On PATCH, omit it to keep the current password."
        ),
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
            "is_active",
            "profile_photo",
            "password",
        ]
        read_only_fields = ["id"]
        extra_kwargs = {
            "username": {"help_text": "Unique login name."},
            "first_name": {"help_text": "First name."},
            "last_name": {"help_text": "Last name."},
            "email": {"help_text": "The user's e-mail address."},
            "role": {"help_text": "`ADMIN` (administrator) or `USER`. Defaults to `USER`."},
            "is_active": {"help_text": "Whether the account is active. Set to `true` to reactivate it."},
            "profile_photo": {
                "help_text": "Profile picture, uploaded as a file (`multipart/form-data`). Optional."
            },
        }

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        instance = super().update(instance, validated_data)
        if password:
            instance.set_password(password)
            instance.save(update_fields=["password"])
        return instance


class LocationSerializer(UniqueNameMixin, serializers.ModelSerializer):
    name_label = "location"

    class Meta:
        model = Location
        fields = ["id", "name", "description", "is_active"]
        read_only_fields = ["id"]
        extra_kwargs = {
            "name": {"help_text": "Location name (up to 100 characters, unique ignoring case)."},
            "description": {"help_text": "Free-form description. Optional."},
            "is_active": {"help_text": "Whether the location is active. Defaults to `true`."},
        }


class _HardwareModelSerializer(UniqueNameMixin, serializers.ModelSerializer):
    """Shared fields of the equipment and sensor model catalogues."""

    class Meta:
        fields = ["id", "name", "manufacturer", "description"]
        read_only_fields = ["id"]
        extra_kwargs = {
            "name": {"help_text": "Model name (up to 100 characters, unique ignoring case)."},
            "manufacturer": {"help_text": "Manufacturer (up to 100 characters). Optional."},
            "description": {"help_text": "Free-form description. Optional."},
        }


class EquipmentModelSerializer(_HardwareModelSerializer):
    name_label = "equipment model"

    class Meta(_HardwareModelSerializer.Meta):
        model = EquipmentModel


class SensorModelSerializer(_HardwareModelSerializer):
    name_label = "sensor model"

    class Meta(_HardwareModelSerializer.Meta):
        model = SensorModel


class MicrocontrollerSerializer(serializers.ModelSerializer):
    equipment_model_name = serializers.CharField(source="equipment_model.name", read_only=True)
    location_name = serializers.CharField(source="location.name", read_only=True)

    class Meta:
        model = Microcontroller
        fields = [
            "id",
            "equipment_model",
            "equipment_model_name",
            "location",
            "location_name",
            "mac_address",
            "latitude",
            "longitude",
            "notes",
            "registered_at",
            "is_active",
        ]
        read_only_fields = ["id", "registered_at"]
        extra_kwargs = {
            "equipment_model": {"help_text": "Id of the equipment model."},
            "location": {"help_text": "Id of the location where the microcontroller is installed."},
            "mac_address": {
                "help_text": "MAC address as `XX:XX:XX:XX:XX:XX` (hexadecimal, converted to upper case). Unique."
            },
            "latitude": {"help_text": "Latitude in decimal degrees, from -90 to 90 (up to 6 decimal places)."},
            "longitude": {"help_text": "Longitude in decimal degrees, from -180 to 180 (up to 6 decimal places)."},
            "notes": {"help_text": "Free-form notes. Optional."},
            "is_active": {"help_text": "Whether the device is active. Defaults to `true`."},
        }

    def validate_mac_address(self, value):
        mac = value.strip().upper()

        if not MAC_ADDRESS_PATTERN.fullmatch(mac):
            raise serializers.ValidationError(
                "The MAC address must use the format XX:XX:XX:XX:XX:XX."
            )

        duplicates = Microcontroller.objects.filter(mac_address__iexact=mac)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                "A microcontroller with this MAC address already exists."
            )

        return mac


class SensorSerializer(serializers.ModelSerializer):
    sensor_model_name = serializers.CharField(source="sensor_model.name", read_only=True)
    microcontroller_mac = serializers.CharField(
        source="microcontroller.mac_address", read_only=True
    )
    kind_display = serializers.CharField(source="get_kind_display", read_only=True)
    unit_display = serializers.CharField(source="get_unit_display", read_only=True)

    class Meta:
        model = Sensor
        fields = [
            "id",
            "sensor_model",
            "sensor_model_name",
            "microcontroller",
            "microcontroller_mac",
            "kind",
            "kind_display",
            "unit",
            "unit_display",
            "is_active",
            "registered_at",
        ]
        read_only_fields = ["id", "registered_at"]
        extra_kwargs = {
            "sensor_model": {"help_text": "Id of the sensor model."},
            "microcontroller": {"help_text": "Id of the microcontroller the sensor is wired to."},
            "kind": {"help_text": "Quantity measured: `TEMP`, `HUMI`, `LUMI` or `PASS`."},
            "unit": {
                "help_text": (
                    "Unit of measurement; it must match the kind: "
                    "`TEMP`→`C`, `HUMI`→`%`, `LUMI`→`LUX`, `PASS`→`UNIT`."
                )
            },
            "is_active": {"help_text": "Whether the sensor is active. Defaults to `true`."},
        }

    def validate(self, attrs):
        kind = attrs.get("kind", getattr(self.instance, "kind", None))
        unit = attrs.get("unit", getattr(self.instance, "unit", None))

        if kind and unit:
            expected = Sensor.UNIT_FOR_KIND.get(kind)
            if unit != expected:
                raise serializers.ValidationError({
                    "unit": f"This kind of sensor requires the unit '{expected}'."
                })

        return attrs


class ReadingSerializer(serializers.ModelSerializer):
    sensor_kind = serializers.CharField(source="sensor.get_kind_display", read_only=True)
    sensor_unit = serializers.CharField(source="sensor.get_unit_display", read_only=True)
    sensor_model_name = serializers.CharField(source="sensor.sensor_model.name", read_only=True)
    microcontroller_mac = serializers.CharField(
        source="sensor.microcontroller.mac_address", read_only=True
    )

    class Meta:
        model = Reading
        fields = [
            "id",
            "sensor",
            "sensor_kind",
            "sensor_unit",
            "sensor_model_name",
            "microcontroller_mac",
            "value",
            "measured_at",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
        extra_kwargs = {
            "sensor": {
                "help_text": "Id of the sensor. It must be active and belong to an active microcontroller."
            },
            "value": {"help_text": "Measured value (up to 12 digits, 4 decimal places)."},
            "measured_at": {
                "help_text": "When the measurement was taken, ISO 8601 (e.g. `2026-10-29T13:30:00Z`)."
            },
        }

    def validate_sensor(self, sensor):
        if not sensor.is_active:
            raise serializers.ValidationError("Cannot record readings for an inactive sensor.")
        if not sensor.microcontroller.is_active:
            raise serializers.ValidationError(
                "Cannot record readings for an inactive microcontroller."
            )
        return sensor


class MaintenanceRecordSerializer(serializers.ModelSerializer):
    sensor_kind = serializers.CharField(source="sensor.get_kind_display", read_only=True)
    sensor_model_name = serializers.CharField(source="sensor.sensor_model.name", read_only=True)
    microcontroller_mac = serializers.CharField(
        source="sensor.microcontroller.mac_address", read_only=True
    )
    location_name = serializers.CharField(
        source="sensor.microcontroller.location.name", read_only=True
    )

    class Meta:
        model = MaintenanceRecord
        fields = [
            "id",
            "sensor",
            "sensor_kind",
            "sensor_model_name",
            "microcontroller_mac",
            "location_name",
            "performed_at",
            "description",
            "technician",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
        extra_kwargs = {
            "sensor": {"help_text": "Id of the sensor that was serviced."},
            "performed_at": {
                "help_text": "Date and time of the intervention, ISO 8601 (e.g. `2026-10-29T09:00:00Z`). Cannot be in the future."
            },
            "description": {"help_text": "What was done (cannot be blank)."},
            "technician": {"help_text": "Name of the person who did the work (up to 150 characters)."},
        }

    def validate_performed_at(self, value):
        if value > timezone.now():
            raise serializers.ValidationError("The maintenance date cannot be in the future.")
        return value

    def validate_description(self, value):
        description = value.strip()
        if not description:
            raise serializers.ValidationError("The maintenance description cannot be blank.")
        return description

    def validate_technician(self, value):
        technician = value.strip()
        if not technician:
            raise serializers.ValidationError("The technician name cannot be blank.")
        return technician


class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "user",
            "username",
            "action",
            "model_name",
            "object_id",
            "object_repr",
            "changes",
            "timestamp",
            "ip_address",
            "request_method",
            "request_path",
        ]
        read_only_fields = fields
        extra_kwargs = {
            "user": {"help_text": "Id of the user who performed the action (null if the user was removed)."},
            "action": {"help_text": "One of CREATE, UPDATE, DELETE, ACTIVATE or DEACTIVATE."},
            "model_name": {"help_text": "Affected model (e.g. `monitoring.Sensor`)."},
            "object_id": {"help_text": "Id of the affected object."},
            "object_repr": {"help_text": "Text representation of the object when the action happened."},
            "changes": {"help_text": "Details of the change (e.g. `{\"fields\": [\"name\"]}`)."},
            "timestamp": {"help_text": "When the entry was recorded."},
            "ip_address": {"help_text": "Source IP address of the request."},
            "request_method": {"help_text": "HTTP method used."},
            "request_path": {"help_text": "Path of the request."},
        }


class DateOrDateTimeField(serializers.Field):
    """
    Accepts `YYYY-MM-DD` or an ISO 8601 datetime. A bare date becomes the
    start of that day, or its last microsecond when `end_of_day=True`.
    """

    default_error_messages = {
        "invalid": "Provide a date (YYYY-MM-DD) or an ISO 8601 datetime.",
    }

    def __init__(self, end_of_day=False, **kwargs):
        self.end_of_day = end_of_day
        super().__init__(**kwargs)

    def to_internal_value(self, data):
        raw = str(data).strip()

        try:
            day = parse_date(raw)
            moment = None if day else parse_datetime(raw)
        except ValueError:
            self.fail("invalid")

        if day:
            result = datetime.combine(day, time.max if self.end_of_day else time.min)
        elif moment:
            result = moment
        else:
            self.fail("invalid")

        if timezone.is_naive(result):
            result = timezone.make_aware(result, timezone.get_current_timezone())

        return result

    def to_representation(self, value):
        return value.isoformat()


class SummaryPeriodSerializer(serializers.Serializer):
    """Validates the `?date_from=...&date_to=...` query of the sensor summary."""

    date_from = DateOrDateTimeField(required=False)
    date_to = DateOrDateTimeField(required=False, end_of_day=True)

    def validate(self, attrs):
        start = attrs.get("date_from")
        end = attrs.get("date_to")

        if start and end and start > end:
            raise serializers.ValidationError({
                "date_to": "The end date must be on or after the start date."
            })

        return attrs


class SensorSummarySerializer(serializers.Serializer):
    sensor = serializers.IntegerField()
    kind = serializers.CharField()
    kind_display = serializers.CharField()
    unit = serializers.CharField()
    unit_display = serializers.CharField()
    sensor_model_name = serializers.CharField()
    microcontroller_mac = serializers.CharField()
    date_from = serializers.DateTimeField(allow_null=True)
    date_to = serializers.DateTimeField(allow_null=True)
    reading_count = serializers.IntegerField()
    min_value = serializers.FloatField(allow_null=True)
    max_value = serializers.FloatField(allow_null=True)
    avg_value = serializers.FloatField(allow_null=True)
