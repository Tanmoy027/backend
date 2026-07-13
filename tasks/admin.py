"""
Django admin configuration for the tasks app.

Registers ``Task`` and ``Tag`` with sensible list displays, filters,
and search fields so that project administrators can manage board data
directly from the Django admin interface.
"""

from django.contrib import admin

from .models import Tag, Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """Admin view for ``Task`` — optimised for quick triage and filtering."""

    list_display = ['title', 'status', 'priority', 'due_date', 'owner', 'order']
    list_filter = ['status', 'priority', 'due_date']
    search_fields = ['title', 'description']
    ordering = ['order', '-created_at']


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """Admin view for ``Tag`` — simple name + timestamp listing."""

    list_display = ['name', 'created_at']
    search_fields = ['name']
