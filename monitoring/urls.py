from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views
from .jwt_views import LoginView, RefreshView, VerifyView

router = DefaultRouter()
router.register("users", views.UserViewSet, basename="user")
router.register("locations", views.LocationViewSet, basename="location")
router.register("equipment-models", views.EquipmentModelViewSet, basename="equipment-model")
router.register("microcontrollers", views.MicrocontrollerViewSet, basename="microcontroller")
router.register("sensor-models", views.SensorModelViewSet, basename="sensor-model")
router.register("sensors", views.SensorViewSet, basename="sensor")
router.register("readings", views.ReadingViewSet, basename="reading")
router.register("maintenance-records", views.MaintenanceRecordViewSet, basename="maintenance-record")

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="token_obtain_pair"),
    path("auth/refresh/", RefreshView.as_view(), name="token_refresh"),
    path("auth/verify/", VerifyView.as_view(), name="token_verify"),
    path("audit-logs/", views.AuditLogListView.as_view(), name="audit-log-list"),
    path("", include(router.urls)),
]
