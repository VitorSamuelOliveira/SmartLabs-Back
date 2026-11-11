"""
Client-controlled ordering for list endpoints.

    class ReadingViewSet(OrderingMixin, viewsets.ModelViewSet):
        sortable_fields = {"measured_at": "measured_at", "value": "value"}

    GET /api/readings/?ordering=-value
    GET /api/readings/?ordering=sensor,-measured_at

Without `ordering`, the default ordering of the queryset applies.
"""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter
from rest_framework.exceptions import ValidationError

ORDERING_PARAM = "ordering"


def ordering_parameter(fields, default):
    """Build the OpenAPI `ordering` query parameter for a list endpoint."""
    allowed = ", ".join(f"`{name}`" for name in fields)
    return OpenApiParameter(
        ORDERING_PARAM,
        OpenApiTypes.STR,
        OpenApiParameter.QUERY,
        required=False,
        description=(
            f"Sorts the result. Accepted fields: {allowed}. Prefix a field with "
            "`-` for descending order and separate fields with commas "
            "(e.g. `-value,measured_at`). "
            f"Without this parameter the default order is `{default}`. "
            "An unknown field returns a 400 error."
        ),
    )


class OrderingMixin:
    """
    `sortable_fields` maps the public field name (used in the URL) to an ORM
    path, so related columns can be sorted on without exposing the schema.
    """

    sortable_fields = {}

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)

        # Only listings are sortable; detail, update and delete ignore it.
        if getattr(self, "action", "list") != "list":
            return queryset

        clauses = self._ordering_clauses()
        if not clauses:
            return queryset

        # The primary key breaks ties so pagination stays stable.
        return queryset.order_by(*clauses, "pk")

    def _ordering_clauses(self):
        raw = self.request.query_params.get(ORDERING_PARAM, "")
        terms = [term.strip() for term in raw.split(",") if term.strip()]

        clauses, unknown, seen = [], [], set()
        for term in terms:
            descending = term.startswith("-")
            field = term.lstrip("-")

            if field not in self.sortable_fields:
                unknown.append(field or term)
                continue
            if field in seen:
                continue
            seen.add(field)

            path = self.sortable_fields[field]
            clauses.append(f"-{path}" if descending else path)

        if unknown:
            allowed = ", ".join(self.sortable_fields)
            raise ValidationError({
                ORDERING_PARAM: (
                    f"Invalid field(s): {', '.join(unknown)}. Use one of: "
                    f"{allowed} (prefix with '-' for descending order)."
                )
            })

        return clauses
