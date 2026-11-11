"""Audit trail: a recorder function and a viewset mixin that uses it."""
from django.db import transaction
from django.db.models import ProtectedError
from rest_framework import status
from rest_framework.exceptions import APIException

from .models import AuditLog


class ProtectedObjectError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "This record is still referenced by other records and cannot be deleted."
    default_code = "protected_object"


def record_audit(request, action, instance, changes=None):
    """Write one audit entry describing what `request` did to `instance`."""
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated):
        user = None

    return AuditLog.objects.create(
        user=user,
        action=action,
        model_name=instance._meta.label,
        object_id=str(instance.pk),
        object_repr=str(instance)[:255],
        changes=changes or {},
        ip_address=request.META.get("REMOTE_ADDR"),
        request_method=request.method,
        request_path=request.path[:500],
    )


class AuditedModelViewSetMixin:
    """
    Records create/update/delete operations of a ModelViewSet.

    Models with an `is_active` flag are deactivated instead of deleted.
    """

    def perform_create(self, serializer):
        with transaction.atomic():
            instance = serializer.save()
            record_audit(
                self.request,
                AuditLog.Action.CREATE,
                instance,
                {"fields": list(serializer.validated_data)},
            )

    def perform_update(self, serializer):
        fields = list(serializer.validated_data)
        was_active = getattr(serializer.instance, "is_active", None)

        with transaction.atomic():
            instance = serializer.save()
            action = self._update_action(
                fields, was_active, getattr(instance, "is_active", None)
            )
            record_audit(self.request, action, instance, {"fields": fields})

    def perform_destroy(self, instance):
        try:
            with transaction.atomic():
                if hasattr(instance, "is_active"):
                    self._deactivate(instance)
                else:
                    record_audit(self.request, AuditLog.Action.DELETE, instance)
                    instance.delete()
        except ProtectedError:
            raise ProtectedObjectError()

    def _deactivate(self, instance):
        # Deleting an already inactive record is a no-op.
        if not instance.is_active:
            return

        instance.is_active = False
        instance.save(update_fields=["is_active"])
        record_audit(
            self.request,
            AuditLog.Action.DEACTIVATE,
            instance,
            {"fields": ["is_active"]},
        )

    @staticmethod
    def _update_action(fields, was_active, is_active):
        if "is_active" in fields:
            if was_active is False and is_active is True:
                return AuditLog.Action.ACTIVATE
            if was_active is True and is_active is False:
                return AuditLog.Action.DEACTIVATE
        return AuditLog.Action.UPDATE
