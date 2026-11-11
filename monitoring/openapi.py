"""
OpenAPI (drf-spectacular) helpers: shared error responses and a decorator
that documents the six actions of a CRUD viewset in one place.
"""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import serializers


class ErrorDetailSerializer(serializers.Serializer):
    """Standard DRF error body used for 401, 403, 404 and 409."""

    detail = serializers.CharField(help_text="Message describing the error.")


def _error_response(description, example_name, body, status_code):
    return OpenApiResponse(
        response=ErrorDetailSerializer,
        description=description,
        examples=[
            OpenApiExample(
                example_name, value=body, response_only=True, status_codes=[status_code]
            )
        ],
    )


BAD_REQUEST = OpenApiResponse(
    response=OpenApiTypes.OBJECT,
    description=(
        "Invalid data. The body is an object whose keys are the offending "
        "field (or parameter) names and whose values are lists of messages."
    ),
    examples=[
        OpenApiExample(
            "Validation error",
            value={"field": ["Message explaining the problem."]},
            response_only=True,
            status_codes=["400"],
        )
    ],
)

UNAUTHORIZED = _error_response(
    "Missing, invalid or expired JWT.",
    "Not authenticated",
    {"detail": "Authentication credentials were not provided."},
    "401",
)

FORBIDDEN = _error_response(
    "Not allowed. Reading (GET) is open to any authenticated user; creating, "
    "updating and deleting requires the administrator role.",
    "Forbidden",
    {"detail": "You do not have permission to perform this action."},
    "403",
)

NOT_FOUND = _error_response(
    "Record not found.",
    "Not found",
    {"detail": "No Location matches the given query."},
    "404",
)

CONFLICT = _error_response(
    "The record is still referenced by other records.",
    "Protected record",
    {"detail": "This record is still referenced by other records and cannot be deleted."},
    "409",
)

PARAM_ID = OpenApiParameter(
    "id",
    OpenApiTypes.INT,
    OpenApiParameter.PATH,
    description="Numeric id of the record.",
)

PARAM_IS_ACTIVE = OpenApiParameter(
    "is_active",
    OpenApiTypes.BOOL,
    OpenApiParameter.QUERY,
    required=False,
    description=(
        "Filters by status: `true` (active) or `false` (inactive). Without it "
        "every record is returned. Any other value returns a 400 error."
    ),
)

PARAM_SENSOR = OpenApiParameter(
    "sensor",
    OpenApiTypes.INT,
    OpenApiParameter.QUERY,
    required=False,
    description="Filters by sensor id.",
)

PARAM_LOCATION = OpenApiParameter(
    "location",
    OpenApiTypes.INT,
    OpenApiParameter.QUERY,
    required=False,
    description="Filters by the id of the location where the sensor's microcontroller is installed.",
)

PARAM_DATE_FROM = OpenApiParameter(
    "date_from",
    OpenApiTypes.DATE,
    OpenApiParameter.QUERY,
    required=False,
    description="Start date (inclusive), `YYYY-MM-DD`.",
)

PARAM_DATE_TO = OpenApiParameter(
    "date_to",
    OpenApiTypes.DATE,
    OpenApiParameter.QUERY,
    required=False,
    description="End date (inclusive), `YYYY-MM-DD`. Must not be earlier than `date_from`.",
)


def crud_docs(
    *,
    tag,
    serializer,
    singular,
    plural,
    delete_note,
    list_params=None,
    list_description="",
    request_example=None,
    response_example=None,
    protected_delete=False,
):
    """
    Document the list/retrieve/create/update/partial_update/destroy actions.

    `delete_note` explains what DELETE does (soft deactivation or removal).
    `protected_delete` adds the 409 response for models that other tables
    reference. The examples are optional dicts shown in Swagger.
    """
    request_examples = []
    response_examples = []

    if request_example:
        request_examples.append(
            OpenApiExample(f"{singular.capitalize()} example", value=request_example, request_only=True)
        )
    if response_example:
        response_examples.append(
            OpenApiExample(f"{singular.capitalize()} example", value=response_example, response_only=True)
        )

    def single(description):
        return OpenApiResponse(
            response=serializer, description=description, examples=response_examples
        )

    read_errors = {401: UNAUTHORIZED, 403: FORBIDDEN}
    write_errors = {400: BAD_REQUEST, 401: UNAUTHORIZED, 403: FORBIDDEN}
    item_errors = {401: UNAUTHORIZED, 403: FORBIDDEN, 404: NOT_FOUND}
    delete_errors = {**item_errors, **({409: CONFLICT} if protected_delete else {})}

    return extend_schema_view(
        list=extend_schema(
            tags=[tag],
            summary=f"List {plural}",
            description=list_description or f"Returns the list of {plural}.",
            parameters=list_params or [],
            responses={
                200: serializer,
                **({400: BAD_REQUEST} if list_params else {}),
                **read_errors,
            },
        ),
        retrieve=extend_schema(
            tags=[tag],
            summary=f"Get {singular}",
            description=f"Returns the {singular} with the given id.",
            parameters=[PARAM_ID],
            responses={200: single("Record found."), **item_errors},
        ),
        create=extend_schema(
            tags=[tag],
            summary=f"Create {singular}",
            description=(
                f"Creates a new {singular}. Read-only fields (such as `id`) are "
                "ignored if sent. The operation is recorded in the audit log."
            ),
            examples=request_examples,
            responses={201: single("Record created."), **write_errors},
        ),
        update=extend_schema(
            tags=[tag],
            summary=f"Replace {singular}",
            description=(
                f"Updates **all** editable fields of the {singular} (PUT). "
                "To change only some fields, use PATCH."
            ),
            parameters=[PARAM_ID],
            examples=request_examples,
            responses={200: single("Record updated."), **write_errors, 404: NOT_FOUND},
        ),
        partial_update=extend_schema(
            tags=[tag],
            summary=f"Update {singular}",
            description=f"Updates only the fields sent for the {singular} (PATCH).",
            parameters=[PARAM_ID],
            responses={200: single("Record updated."), **write_errors, 404: NOT_FOUND},
        ),
        destroy=extend_schema(
            tags=[tag],
            summary=f"Delete {singular}",
            description=delete_note,
            parameters=[PARAM_ID],
            responses={
                204: OpenApiResponse(description="Done; the response has no body."),
                **delete_errors,
            },
        ),
    )
