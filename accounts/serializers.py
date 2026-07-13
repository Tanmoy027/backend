"""
Serializers for the accounts app.

Provides serializers for user registration, user read-only representation,
and a custom JWT token pair that embeds the user's email in the token claims.
"""

from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    """
    Handles new-user registration.

    Accepts email, password, and password2 (confirmation).  Validates that
    both passwords match, that the email is not already taken, and creates
    the user on save.
    """

    email = serializers.EmailField(
        required=True,
        help_text="A valid, unique email address.",
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        min_length=8,
        style={"input_type": "password"},
        help_text="Must be at least 8 characters.",
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
        label="Confirm password",
        help_text="Must match the password field.",
    )
    first_name = serializers.CharField(required=False, default="")
    last_name = serializers.CharField(required=False, default="")

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_email(self, value):
        """Ensure the email address is not already registered."""
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "A user with this email already exists."
            )
        return value.lower()

    def validate(self, attrs):
        """Ensure password and password2 match."""
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError(
                {"password2": "Passwords do not match."}
            )
        return attrs

    # ------------------------------------------------------------------
    # Creation
    # ------------------------------------------------------------------

    def create(self, validated_data):
        """
        Create and return a new User instance.

        The confirmation field (password2) is discarded before creating the
        user because the model only stores a single hashed password.
        """
        validated_data.pop("password2")
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
        )
        return user


class UserSerializer(serializers.ModelSerializer):
    """
    Read-only serializer that exposes safe, non-sensitive user information.
    Used in responses after registration or when fetching user profiles.
    """

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name"]
        read_only_fields = fields


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Extends the default simplejwt TokenObtainPairSerializer to embed
    the user's email inside the JWT claims.

    This allows the frontend to decode the access token and display the
    current user's email without an extra API call.
    """

    @classmethod
    def get_token(cls, user):
        """Add custom claims (email) to the JWT payload."""
        token = super().get_token(user)
        token["email"] = user.email
        return token
