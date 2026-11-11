"""
JWT endpoints. They subclass the simplejwt views only to attach OpenAPI
documentation; behaviour is unchanged.
"""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import serializers
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

TAG = "Authentication"


class TokenPairResponseSerializer(serializers.Serializer):
    access = serializers.CharField(
        help_text=(
            "Short-lived access token (25 min). Send it as "
            "`Authorization: Bearer <access>`."
        )
    )
    refresh = serializers.CharField(
        help_text="Renewal token (12 h). Exchange it at `/api/auth/refresh/`."
    )


class AccessTokenResponseSerializer(serializers.Serializer):
    access = serializers.CharField(help_text="New access token.")


_INVALID_TOKEN = OpenApiResponse(
    response=OpenApiTypes.OBJECT,
    description="Invalid or expired token.",
    examples=[
        OpenApiExample(
            "Invalid token",
            value={"detail": "Token is invalid or expired", "code": "token_not_valid"},
            response_only=True,
            status_codes=["401"],
        )
    ],
)

_BAD_CREDENTIALS = OpenApiResponse(
    response=OpenApiTypes.OBJECT,
    description="Invalid credentials.",
    examples=[
        OpenApiExample(
            "Invalid credentials",
            value={"detail": "No active account found with the given credentials"},
            response_only=True,
            status_codes=["401"],
        )
    ],
)


@extend_schema_view(
    post=extend_schema(
        tags=[TAG],
        summary="Log in (obtain JWT tokens)",
        description=(
            "Authenticates with `username` and `password` and returns a JWT "
            "pair. Paste the `access` token into Swagger's **Authorize** "
            "dialog or send it as `Authorization: Bearer <access>`."
        ),
        examples=[
            OpenApiExample(
                "Credentials",
                value={"username": "admin", "password": "a-strong-password"},
                request_only=True,
            )
        ],
        responses={200: TokenPairResponseSerializer, 401: _BAD_CREDENTIALS},
    )
)
class LoginView(TokenObtainPairView):
    pass


@extend_schema_view(
    post=extend_schema(
        tags=[TAG],
        summary="Refresh access token",
        description="Exchanges a valid `refresh` token for a new `access` token.",
        responses={200: AccessTokenResponseSerializer, 401: _INVALID_TOKEN},
    )
)
class RefreshView(TokenRefreshView):
    pass


@extend_schema_view(
    post=extend_schema(
        tags=[TAG],
        summary="Verify token",
        description=(
            "Checks whether a token (access or refresh) is valid. Returns 200 "
            "with an empty body (`{}`) when it is."
        ),
        responses={
            200: OpenApiResponse(
                response=OpenApiTypes.OBJECT, description="Valid token (empty body)."
            ),
            401: _INVALID_TOKEN,
        },
    )
)
class VerifyView(TokenVerifyView):
    pass
