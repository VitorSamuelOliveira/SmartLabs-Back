"""API viewsets."""
from django.db.models import Avg, Count, Max, Min
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
)
from rest_framework import generics, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, IsAuthenticated


from .audit import AuditedModelViewSetMixin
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
from .openapi import (
    BAD_REQUEST,
    FORBIDDEN,
    NOT_FOUND,
    PARAM_DATE_FROM,
    PARAM_DATE_TO,
    PARAM_IS_ACTIVE,
    PARAM_LOCATION,
    PARAM_SENSOR,
    UNAUTHORIZED,
    crud_docs,
)
from .ordering import OrderingMixin, ordering_parameter
from .permissions import IsAdminOrReadOnly
from .query_params import (
    ActiveFilterMixin,
    DateRangeFilterMixin,
    SensorScopeFilterMixin,
    read_date_range,
    read_int,
)
from .serializers import (
    AuditLogSerializer,
    EquipmentModelSerializer,
    LocationSerializer,
    MaintenanceRecordSerializer,
    MicrocontrollerSerializer,
    ReadingSerializer,
    SensorModelSerializer,
    SensorSerializer,
    SensorSummarySerializer,
    SummaryPeriodSerializer,
    UserSerializer,
)

# Fields accepted by `?ordering=` on each list endpoint
# (public name -> ORM lookup).


USER_SORT_FIELDS = {
    "id": "id",
    "username": "username",
    "first_name": "first_name",
    "last_name": "last_name",
    "email": "email",
    "role": "role",
}
LOCATION_SORT_FIELDS = {"id": "id", "name": "name", "is_active": "is_active"}
HARDWARE_MODEL_SORT_FIELDS = {"id": "id", "name": "name", "manufacturer": "manufacturer"}
MICROCONTROLLER_SORT_FIELDS = {
    "id": "id",
    "mac_address": "mac_address",
    "equipment_model_name": "equipment_model__name",
    "location_name": "location__name",
    "registered_at": "registered_at",
    "is_active": "is_active",
}
SENSOR_SORT_FIELDS = {
    "id": "id",
    "kind": "kind",
    "unit": "unit",
    "sensor_model_name": "sensor_model__name",
    "microcontroller_mac": "microcontroller__mac_address",
    "registered_at": "registered_at",
    "is_active": "is_active",
}
READING_SORT_FIELDS = {
    "id": "id",
    "measured_at": "measured_at",
    "value": "value",
    "sensor": "sensor_id",
    "created_at": "created_at",
}
MAINTENANCE_SORT_FIELDS = {
    "id": "id",
    "performed_at": "performed_at",
    "technician": "technician",
    "sensor": "sensor_id",
    "location_name": "sensor__microcontroller__location__name",
    "created_at": "created_at",
}
AUDIT_SORT_FIELDS = {
    "id": "id",
    "timestamp": "timestamp",
    "action": "action",
    "model_name": "model_name",
    "user_id": "user_id",
}


class BaseModelViewSet(AuditedModelViewSetMixin, OrderingMixin, viewsets.ModelViewSet):
    """Audited, sortable CRUD viewset with the project's permission rules."""

    permission_classes = [IsAdminOrReadOnly]

@crud_docs(
    tag="Users",
    serializer=UserSerializer,
    singular="user",
    plural="users",
    list_params=[ordering_parameter(USER_SORT_FIELDS, "id")],
    list_description="Lists all users (ordered by id by default). The password is never returned.",
    delete_note=(
        "Does not remove the record: it **deactivates** the user "
        "(`is_active=false`) and writes an audit entry. If the user is already "
        "inactive nothing changes."
    ),
    request_example={
        "username": "maria.silva",
        "first_name": "Maria",
        "last_name": "Silva",
        "email": "maria@example.com",
        "role": "USER",
        "is_active": True,
        "password": "at-least-8-chars",
    },
    response_example={
        "id": 3,
        "username": "maria.silva",
        "first_name": "Maria",
        "last_name": "Silva",
        "email": "maria@example.com",
        "role": "USER",
        "is_active": True,
        "profile_photo": "http://localhost:8000/media/users/photo.png",
    },
)
class UserViewSet(BaseModelViewSet):
    sortable_fields = USER_SORT_FIELDS
    queryset = User.objects.order_by("id")
    serializer_class = UserSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    permission_classes = [IsAdminOrReadOnly]

    @extend_schema(
        tags=["Users"],
        summary="Get current user profile",
        description="Returns the profile details of the currently authenticated user.",
        responses={
            200: UserSerializer,
            401: UNAUTHORIZED,
        },
    )
    @action(
        detail=False,
        methods=["get"],
        url_path="me",
        permission_classes=[IsAuthenticated],
    )
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)



@crud_docs(
    tag="Locations",
    serializer=LocationSerializer,
    singular="location",
    plural="locations",
    list_params=[ordering_parameter(LOCATION_SORT_FIELDS, "name")],
    list_description="Lists the places where microcontrollers are installed (alphabetical by default).",
    delete_note=(
        "**Deactivates** the location (`is_active=false`) instead of removing "
        "it, and writes an audit entry."
    ),
    request_example={"name": "Lab 1", "description": "Block A, ground floor", "is_active": True},
    response_example={"id": 1, "name": "Lab 1", "description": "Block A, ground floor", "is_active": True},
)
class LocationViewSet(BaseModelViewSet):
    sortable_fields = LOCATION_SORT_FIELDS
    queryset = Location.objects.all()
    serializer_class = LocationSerializer


@crud_docs(
    tag="Equipment models",
    serializer=EquipmentModelSerializer,
    singular="equipment model",
    plural="equipment models",
    list_params=[ordering_parameter(HARDWARE_MODEL_SORT_FIELDS, "name")],
    delete_note=(
        "Removes the record **permanently**. A model that is still used by "
        "microcontrollers cannot be deleted (409)."
    ),
    protected_delete=True,
    request_example={
        "name": "ESP32-WROOM",
        "manufacturer": "Espressif",
        "description": "Microcontroller with Wi-Fi and Bluetooth",
    },
    response_example={
        "id": 1,
        "name": "ESP32-WROOM",
        "manufacturer": "Espressif",
        "description": "Microcontroller with Wi-Fi and Bluetooth",
    },
)
class EquipmentModelViewSet(BaseModelViewSet):
    sortable_fields = HARDWARE_MODEL_SORT_FIELDS
    queryset = EquipmentModel.objects.all()
    serializer_class = EquipmentModelSerializer


@crud_docs(
    tag="Microcontrollers",
    serializer=MicrocontrollerSerializer,
    singular="microcontroller",
    plural="microcontrollers",
    list_params=[PARAM_IS_ACTIVE, ordering_parameter(MICROCONTROLLER_SORT_FIELDS, "id")],
    list_description="Lists the microcontrollers, optionally filtered by status (`is_active`).",
    delete_note=(
        "**Deactivates** the microcontroller (`is_active=false`) instead of "
        "removing it. While inactive, readings cannot be recorded for its sensors."
    ),
    request_example={
        "equipment_model": 1,
        "location": 1,
        "mac_address": "A4:CF:12:9B:3E:01",
        "latitude": "-23.550520",
        "longitude": "-46.633308",
        "notes": "Mounted on the ceiling",
        "is_active": True,
    },
    response_example={
        "id": 1,
        "equipment_model": 1,
        "equipment_model_name": "ESP32-WROOM",
        "location": 1,
        "location_name": "Lab 1",
        "mac_address": "A4:CF:12:9B:3E:01",
        "latitude": "-23.550520",
        "longitude": "-46.633308",
        "notes": "Mounted on the ceiling",
        "registered_at": "2026-10-29T13:30:00Z",
        "is_active": True,
    },
)
class MicrocontrollerViewSet(ActiveFilterMixin, BaseModelViewSet):
    sortable_fields = MICROCONTROLLER_SORT_FIELDS
    queryset = Microcontroller.objects.select_related("equipment_model", "location")
    serializer_class = MicrocontrollerSerializer


@crud_docs(
    tag="Sensor models",
    serializer=SensorModelSerializer,
    singular="sensor model",
    plural="sensor models",
    list_params=[ordering_parameter(HARDWARE_MODEL_SORT_FIELDS, "name")],
    delete_note=(
        "Removes the record **permanently**. A model that is still used by "
        "sensors cannot be deleted (409)."
    ),
    protected_delete=True,
    request_example={
        "name": "DHT22",
        "manufacturer": "Aosong",
        "description": "Temperature and humidity sensor",
    },
    response_example={
        "id": 1,
        "name": "DHT22",
        "manufacturer": "Aosong",
        "description": "Temperature and humidity sensor",
    },
)
class SensorModelViewSet(BaseModelViewSet):
    sortable_fields = HARDWARE_MODEL_SORT_FIELDS
    queryset = SensorModel.objects.all()
    serializer_class = SensorModelSerializer


@crud_docs(
    tag="Sensors",
    serializer=SensorSerializer,
    singular="sensor",
    plural="sensors",
    list_params=[PARAM_IS_ACTIVE, ordering_parameter(SENSOR_SORT_FIELDS, "id")],
    list_description="Lists the sensors, optionally filtered by status (`is_active`).",
    delete_note=(
        "**Deactivates** the sensor (`is_active=false`) instead of removing "
        "it. Inactive sensors do not accept new readings."
    ),
    request_example={
        "sensor_model": 1,
        "microcontroller": 1,
        "kind": "TEMP",
        "unit": "C",
        "is_active": True,
    },
    response_example={
        "id": 1,
        "sensor_model": 1,
        "sensor_model_name": "DHT22",
        "microcontroller": 1,
        "microcontroller_mac": "A4:CF:12:9B:3E:01",
        "kind": "TEMP",
        "kind_display": "Temperature",
        "unit": "C",
        "unit_display": "Degrees Celsius",
        "is_active": True,
        "registered_at": "2026-10-29T13:30:00Z",
    },
)
class SensorViewSet(ActiveFilterMixin, BaseModelViewSet):
    sortable_fields = SENSOR_SORT_FIELDS
    queryset = Sensor.objects.select_related("sensor_model", "microcontroller")
    serializer_class = SensorSerializer

    @extend_schema(
        tags=["Sensors"],
        summary="Sensor statistical summary",
        description=(
            "Returns the number of readings and the minimum, maximum and "
            "average values (rounded to 2 decimals) of a sensor within the "
            "given period. With no parameters every reading counts. When the "
            "period has no readings the count is 0 and the values are `null`."
        ),
        parameters=[
            OpenApiParameter("id", OpenApiTypes.INT, OpenApiParameter.PATH, description="Sensor id."),
            OpenApiParameter(
                "date_from",
                OpenApiTypes.STR,
                OpenApiParameter.QUERY,
                required=False,
                description=(
                    "Start of the period. Accepts a date (`YYYY-MM-DD`, taken "
                    "as 00:00:00) or an ISO 8601 datetime (`2026-10-29T08:00:00Z`)."
                ),
            ),
            OpenApiParameter(
                "date_to",
                OpenApiTypes.STR,
                OpenApiParameter.QUERY,
                required=False,
                description=(
                    "End of the period. Accepts a date (`YYYY-MM-DD`, taken as "
                    "23:59:59.999999) or an ISO 8601 datetime. Must not be "
                    "earlier than `date_from`."
                ),
            ),
        ],
        responses={
            200: OpenApiResponse(
                response=SensorSummarySerializer,
                description="Summary computed.",
                examples=[
                    OpenApiExample(
                        "Summary",
                        value={
                            "sensor": 1,
                            "kind": "TEMP",
                            "kind_display": "Temperature",
                            "unit": "C",
                            "unit_display": "Degrees Celsius",
                            "sensor_model_name": "DHT22",
                            "microcontroller_mac": "A4:CF:12:9B:3E:01",
                            "date_from": "2026-10-01T00:00:00Z",
                            "date_to": "2026-10-29T23:59:59.999999Z",
                            "reading_count": 1440,
                            "min_value": 18.2,
                            "max_value": 31.7,
                            "avg_value": 24.85,
                        },
                        response_only=True,
                    )
                ],
            ),
            400: BAD_REQUEST,
            401: UNAUTHORIZED,
            403: FORBIDDEN,
            404: NOT_FOUND,
        },
    )
    @action(detail=True, methods=["get"], url_path="summary")
    def summary(self, request, pk=None):
        sensor = self.get_object()

        period = SummaryPeriodSerializer(data=request.query_params)
        period.is_valid(raise_exception=True)
        start = period.validated_data.get("date_from")
        end = period.validated_data.get("date_to")

        readings = Reading.objects.filter(sensor=sensor)
        if start:
            readings = readings.filter(measured_at__gte=start)
        if end:
            readings = readings.filter(measured_at__lte=end)

        stats = readings.aggregate(
            count=Count("id"),
            minimum=Min("value"),
            maximum=Max("value"),
            average=Avg("value"),
        )

        def rounded(number):
            return None if number is None else round(float(number), 2)

        payload = {
            "sensor": sensor.pk,
            "kind": sensor.kind,
            "kind_display": sensor.get_kind_display(),
            "unit": sensor.unit,
            "unit_display": sensor.get_unit_display(),
            "sensor_model_name": sensor.sensor_model.name,
            "microcontroller_mac": sensor.microcontroller.mac_address,
            "date_from": start,
            "date_to": end,
            "reading_count": stats["count"],
            "min_value": rounded(stats["minimum"]),
            "max_value": rounded(stats["maximum"]),
            "avg_value": rounded(stats["average"]),
        }
        return Response(SensorSummarySerializer(payload).data)


@crud_docs(
    tag="Readings",
    serializer=ReadingSerializer,
    singular="reading",
    plural="readings",
    list_params=[
        PARAM_SENSOR,
        PARAM_LOCATION,
        PARAM_DATE_FROM,
        PARAM_DATE_TO,
        ordering_parameter(READING_SORT_FIELDS, "-measured_at"),
    ],
    list_description=(
        "Lists the readings, newest first by default (`measured_at` "
        "descending); use `ordering` to sort by time, value, sensor, etc. The "
        "filters can be combined. **Note:** this list is not paginated."
    ),
    delete_note="Removes the reading **permanently** and writes an audit entry.",
    request_example={"sensor": 1, "value": "23.5000", "measured_at": "2026-10-29T13:30:00Z"},
    response_example={
        "id": 100,
        "sensor": 1,
        "sensor_kind": "Temperature",
        "sensor_unit": "Degrees Celsius",
        "sensor_model_name": "DHT22",
        "microcontroller_mac": "A4:CF:12:9B:3E:01",
        "value": "23.5000",
        "measured_at": "2026-10-29T13:30:00Z",
        "created_at": "2026-10-29T13:30:02Z",
    },
)
class ReadingViewSet(
    SensorScopeFilterMixin, DateRangeFilterMixin, BaseModelViewSet
):
    sortable_fields = READING_SORT_FIELDS
    date_field = "measured_at"
    queryset = Reading.objects.select_related(
        "sensor", "sensor__sensor_model", "sensor__microcontroller"
    )
    serializer_class = ReadingSerializer


@crud_docs(
    tag="Maintenance",
    serializer=MaintenanceRecordSerializer,
    singular="maintenance record",
    plural="maintenance records",
    list_params=[
        PARAM_SENSOR,
        PARAM_LOCATION,
        OpenApiParameter(
            "technician",
            OpenApiTypes.STR,
            OpenApiParameter.QUERY,
            required=False,
            description="Filters by technician name (contains the text, ignoring case).",
        ),
        PARAM_DATE_FROM,
        PARAM_DATE_TO,
        ordering_parameter(MAINTENANCE_SORT_FIELDS, "-performed_at"),
    ],
    list_description=(
        "Lists the interventions recorded on sensors, newest first by "
        "default; use `ordering` to sort by date, technician, sensor, etc. "
        "The filters can be combined. For one sensor's history use `?sensor=<id>`."
    ),
    delete_note="Removes the maintenance record **permanently** and writes an audit entry.",
    request_example={
        "sensor": 1,
        "performed_at": "2026-10-29T09:00:00Z",
        "description": "Replaced the worn sensor and recalibrated.",
        "technician": "John Pereira",
    },
    response_example={
        "id": 1,
        "sensor": 1,
        "sensor_kind": "Temperature",
        "sensor_model_name": "DHT22",
        "microcontroller_mac": "A4:CF:12:9B:3E:01",
        "location_name": "Lab 1",
        "performed_at": "2026-10-29T09:00:00Z",
        "description": "Replaced the worn sensor and recalibrated.",
        "technician": "John Pereira",
        "created_at": "2026-10-29T13:45:10Z",
    },
)
class MaintenanceRecordViewSet(
    SensorScopeFilterMixin, DateRangeFilterMixin, BaseModelViewSet
):
    sortable_fields = MAINTENANCE_SORT_FIELDS
    date_field = "performed_at"
    queryset = MaintenanceRecord.objects.select_related(
        "sensor",
        "sensor__sensor_model",
        "sensor__microcontroller",
        "sensor__microcontroller__location",
    )
    serializer_class = MaintenanceRecordSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        technician = self.request.query_params.get("technician")
        if technician:
            queryset = queryset.filter(technician__icontains=technician)
        return queryset


class AuditLogPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100


@extend_schema(
    tags=["Audit"],
    summary="List audit log entries",
    description=(
        "History of the create, update, activate, deactivate and delete "
        "operations performed through the API, newest first. Paginated "
        "(default 10 per page, maximum 100). Read-only."
    ),
    parameters=[
        OpenApiParameter(
            "user_id", OpenApiTypes.INT, OpenApiParameter.QUERY, required=False,
            description="Filters by the id of the user who performed the action.",
        ),
        OpenApiParameter(
            "action", OpenApiTypes.STR, OpenApiParameter.QUERY, required=False,
            enum=AuditLog.Action.values, description="Type of action.",
        ),
        OpenApiParameter(
            "model_name", OpenApiTypes.STR, OpenApiParameter.QUERY, required=False,
            description="Affected model, ignoring case (e.g. `monitoring.Sensor`).",
        ),
        OpenApiParameter(
            "object_id", OpenApiTypes.STR, OpenApiParameter.QUERY, required=False,
            description="Id of the affected object.",
        ),
        PARAM_DATE_FROM,
        PARAM_DATE_TO,
        ordering_parameter(AUDIT_SORT_FIELDS, "-timestamp"),
    ],
    responses={200: AuditLogSerializer, 400: BAD_REQUEST, 401: UNAUTHORIZED, 403: FORBIDDEN},
)
class AuditLogListView(OrderingMixin, generics.ListAPIView):
    sortable_fields = AUDIT_SORT_FIELDS
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminOrReadOnly]    
    pagination_class = AuditLogPagination

    def get_queryset(self):
        queryset = AuditLog.objects.select_related("user")
        params = self.request.query_params

        user_id = read_int(params, "user_id")
        if user_id is not None:
            queryset = queryset.filter(user_id=user_id)

        action_name = params.get("action")
        if action_name:
            if action_name not in AuditLog.Action.values:
                raise ValidationError({"action": "Invalid audit action."})
            queryset = queryset.filter(action=action_name)

        model_name = params.get("model_name")
        if model_name:
            queryset = queryset.filter(model_name__iexact=model_name)

        object_id = params.get("object_id")
        if object_id:
            queryset = queryset.filter(object_id=object_id)

        start, end = read_date_range(params)
        if start:
            queryset = queryset.filter(timestamp__date__gte=start)
        if end:
            queryset = queryset.filter(timestamp__date__lte=end)

        return queryset
