"""
Load the seed CSV files, in foreign-key order, through the API serializers so
every row passes the same validation as a real request.

    python manage.py import_csv
    python manage.py import_csv --directory path/to/csv

Rows that already exist are skipped, so the command can be run repeatedly.
The whole import is rolled back if any row is invalid.
"""
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.dateparse import parse_datetime

from monitoring.models import (
    EquipmentModel,
    Location,
    Microcontroller,
    Reading,
    Sensor,
    SensorModel,
    User,
)
from monitoring.serializers import (
    EquipmentModelSerializer,
    LocationSerializer,
    MicrocontrollerSerializer,
    ReadingSerializer,
    SensorModelSerializer,
    SensorSerializer,
    UserSerializer,
)


@dataclass
class ImportStep:
    label: str
    filename: str
    serializer_class: type
    build_payload: Callable[[dict], dict]
    already_exists: Callable[[dict], bool]
    optional: bool = False


@dataclass
class StepReport:
    label: str
    created: int = 0
    skipped: int = 0
    failed: int = 0
    note: str = ""


# --- Row -> serializer payload -------------------------------------------

def _as_is(row):
    return dict(row)


def _microcontroller_payload(row):
    return {
        "equipment_model": EquipmentModel.objects.get(name__iexact=row["equipment_model_name"]).pk,
        "location": Location.objects.get(name__iexact=row["location_name"]).pk,
        "mac_address": row["mac_address"],
        "latitude": row["latitude"],
        "longitude": row["longitude"],
        "notes": row.get("notes", ""),
        "is_active": row.get("is_active") or "true",
    }


def _sensor_payload(row):
    return {
        "sensor_model": SensorModel.objects.get(name__iexact=row["sensor_model_name"]).pk,
        "microcontroller": Microcontroller.objects.get(
            mac_address__iexact=row["microcontroller_mac"]
        ).pk,
        "kind": row["kind"],
        "unit": row["unit"],
        "is_active": row.get("is_active") or "true",
    }


def _reading_payload(row):
    sensor = Sensor.objects.get(
        microcontroller__mac_address__iexact=row["microcontroller_mac"],
        kind=row["sensor_kind"],
    )
    return {
        "sensor": sensor.pk,
        "value": row["value"],
        "measured_at": row["measured_at"],
    }


# --- Duplicate checks ------------------------------------------------------

def _microcontroller_exists(payload):
    return Microcontroller.objects.filter(mac_address__iexact=payload["mac_address"]).exists()


def _sensor_exists(payload):
    return Sensor.objects.filter(
        microcontroller_id=payload["microcontroller"], kind=payload["kind"]
    ).exists()


def _reading_exists(payload):
    return Reading.objects.filter(
        sensor_id=payload["sensor"],
        measured_at=parse_datetime(payload["measured_at"]),
    ).exists()


IMPORT_STEPS = [
    ImportStep(
        "users", "users.csv", UserSerializer, _as_is,
        lambda p: User.objects.filter(username=p["username"]).exists(),
    ),
    ImportStep(
        "locations", "locations.csv", LocationSerializer, _as_is,
        lambda p: Location.objects.filter(name__iexact=p["name"]).exists(),
    ),
    ImportStep(
        "equipment models", "equipment_models.csv", EquipmentModelSerializer, _as_is,
        lambda p: EquipmentModel.objects.filter(name__iexact=p["name"]).exists(),
    ),
    ImportStep(
        "sensor models", "sensor_models.csv", SensorModelSerializer, _as_is,
        lambda p: SensorModel.objects.filter(name__iexact=p["name"]).exists(),
    ),
    ImportStep(
        "microcontrollers", "microcontrollers.csv", MicrocontrollerSerializer,
        _microcontroller_payload, _microcontroller_exists,
    ),
    ImportStep(
        "sensors", "sensors.csv", SensorSerializer, _sensor_payload, _sensor_exists,
    ),
    ImportStep(
        "readings", "readings.csv", ReadingSerializer, _reading_payload, _reading_exists,
        optional=True,
    ),
]


class Command(BaseCommand):
    help = "Import the seed CSV files (users, catalogues, devices, sensors, readings)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--directory",
            help="Folder holding the CSV files (default: <project>/data/csv).",
        )

    def handle(self, *args, **options):
        directory = (
            Path(options["directory"])
            if options["directory"]
            else Path(settings.BASE_DIR) / "data" / "csv"
        )
        if not directory.is_dir():
            raise CommandError(f"Directory not found: {directory}")

        with transaction.atomic():
            reports = [self._run_step(step, directory) for step in IMPORT_STEPS]
            has_errors = any(report.failed for report in reports)
            if has_errors:
                transaction.set_rollback(True)

        self._print_reports(reports)

        if has_errors:
            raise CommandError("Import aborted: fix the errors above and run it again.")
        self.stdout.write(self.style.SUCCESS("Import finished."))

    def _run_step(self, step, directory):
        report = StepReport(step.label)
        path = directory / step.filename

        if not path.exists():
            if step.optional:
                report.note = f"{step.filename} not found, skipped"
                return report
            raise CommandError(f"Required file not found: {path}")

        with path.open(encoding="utf-8-sig", newline="") as handle:
            for line_number, raw_row in enumerate(csv.DictReader(handle), start=2):
                row = {key: (value or "").strip() for key, value in raw_row.items()}
                self._import_row(step, row, line_number, report)

        return report

    def _import_row(self, step, row, line_number, report):
        try:
            payload = step.build_payload(row)
        except (ObjectDoesNotExist, KeyError) as exc:
            self._fail(report, step, line_number, f"missing reference ({exc})")
            return

        if step.already_exists(payload):
            report.skipped += 1
            return

        serializer = step.serializer_class(data=payload)
        if not serializer.is_valid():
            self._fail(report, step, line_number, serializer.errors)
            return

        serializer.save()
        report.created += 1

    def _fail(self, report, step, line_number, detail):
        report.failed += 1
        self.stderr.write(f"[{step.filename}:{line_number}] {detail}")

    def _print_reports(self, reports):
        for report in reports:
            summary = (
                f"{report.label}: {report.created} created, "
                f"{report.skipped} skipped, {report.failed} failed"
            )
            if report.note:
                summary += f" ({report.note})"
            self.stdout.write(summary)
