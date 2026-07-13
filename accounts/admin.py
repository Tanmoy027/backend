"""
Admin configuration for the accounts app.

Registers the custom User model with the Django admin site, adapting the
default UserAdmin to work with our email-based authentication model
(no username field).
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Admin view for the custom User model.

    Customizations compared to the default UserAdmin:
      - Replaces every reference to 'username' with 'email'.
      - Adjusts fieldsets, add_fieldsets, list_display, search_fields,
        and ordering accordingly.
    """

    # ------------------------------------------------------------------ #
    # List view
    # ------------------------------------------------------------------ #
    list_display = ("email", "first_name", "last_name", "is_staff", "is_active")
    list_filter = ("is_staff", "is_superuser", "is_active")
    search_fields = ("email", "first_name", "last_name")
    ordering = ("-date_joined",)

    # ------------------------------------------------------------------ #
    # Detail / change view
    # ------------------------------------------------------------------ #
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            _("Personal info"),
            {"fields": ("first_name", "last_name")},
        ),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (
            _("Important dates"),
            {"fields": ("last_login", "date_joined")},
        ),
    )

    # ------------------------------------------------------------------ #
    # Add (creation) view
    # ------------------------------------------------------------------ #
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "first_name",
                    "last_name",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
