"""
Custom User model for the 404 Project Not Found backend.

We use email-based authentication instead of Django's default username-based
auth because:
  1. Modern apps overwhelmingly identify users by email.
  2. It removes the friction of choosing a unique username at registration.
  3. Password-reset and verification flows already depend on email, so it is
     the natural primary identifier.

The USERNAME_FIELD is set to 'email' and the username column is removed
entirely to avoid confusion and dead columns in the database.
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    """
    Custom manager for the User model where email is the unique identifier
    for authentication instead of a username.
    """

    def create_user(self, email, password=None, **extra_fields):
        """
        Create and return a regular user with the given email and password.

        Args:
            email: The user's email address (will be normalized).
            password: The raw password (will be hashed automatically).
            **extra_fields: Any additional model fields.

        Raises:
            ValueError: If no email is provided.
        """
        if not email:
            raise ValueError(_("The Email field must be set"))

        email = self.normalize_email(email)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Create and return a superuser with the given email and password.

        Superusers have is_staff=True and is_superuser=True by default.

        Args:
            email: The superuser's email address.
            password: The raw password.
            **extra_fields: Any additional model fields.

        Raises:
            ValueError: If is_staff or is_superuser is explicitly set to False.
        """
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError(_("Superuser must have is_staff=True."))
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(_("Superuser must have is_superuser=True."))

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """
    Custom User model that uses email as the primary identifier instead of
    a username.

    Fields:
        email       – unique, indexed email address (serves as the login).
        first_name  – optional first name.
        last_name   – optional last name.
        is_active   – designates whether the user account is active.
        is_staff    – designates whether the user can access the admin site.
        date_joined – timestamp of account creation (inherited from AbstractUser).
    """

    # Remove the username field entirely; we don't need it.
    username = None

    email = models.EmailField(
        _("email address"),
        unique=True,
        db_index=True,
        help_text=_("Required. A valid email address."),
        error_messages={
            "unique": _("A user with that email already exists."),
        },
    )

    # Tell Django to use email for authentication.
    USERNAME_FIELD = "email"

    # REQUIRED_FIELDS is used by createsuperuser; email is already required
    # as USERNAME_FIELD, so this list is intentionally empty.
    REQUIRED_FIELDS = []

    # Attach the custom manager.
    objects = UserManager()

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")
        ordering = ["-date_joined"]

    def __str__(self):
        return self.email
