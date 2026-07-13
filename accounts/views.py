"""
Views for the accounts app.

Provides endpoints for user registration (with automatic token generation),
JWT login (custom token obtain pair), and token refresh.
"""

from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,  # noqa: F401 – re-exported for use in urls.py
)

from .serializers import (
    CustomTokenObtainPairSerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterView(generics.CreateAPIView):
    """
    POST /api/auth/register/

    Creates a new user account and returns the user's data together with
    a fresh pair of JWT tokens (access + refresh) so the client can
    authenticate immediately without a separate login request.

    Request body:
        - email (string, required)
        - password (string, required, min 8 chars)
        - password2 (string, required, must match password)
        - first_name (string, optional)
        - last_name (string, optional)

    Responses:
        201 Created  – user data + tokens
        400 Bad Request – validation errors
    """

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        """
        Override CreateAPIView.create to attach JWT tokens to the response.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Generate JWT tokens for the newly created user.
        tokens = CustomTokenObtainPairSerializer.get_token(user)

        return Response(
            {
                "user": UserSerializer(user).data,
                "tokens": {
                    "refresh": str(tokens),
                    "access": str(tokens.access_token),
                },
            },
            status=status.HTTP_201_CREATED,
        )


class CustomTokenObtainPairView(TokenObtainPairView):
    """
    POST /api/auth/login/

    Authenticates a user via email + password and returns a JWT token pair
    whose access token includes the user's email in its claims.
    """

    serializer_class = CustomTokenObtainPairSerializer
