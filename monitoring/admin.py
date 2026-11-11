from django.contrib import admin

from .models import MaintenanceRecord


@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(admin.ModelAdmin):
    list_display = ("id", "sensor", "performed_at", "technician")
    list_filter = ("performed_at",)
    search_fields = ("technician", "description")
