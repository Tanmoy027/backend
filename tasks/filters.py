"""
django-filter ``FilterSet`` definitions for the tasks app.

The ``TaskFilter`` covers the four most common query patterns used by the
Kanban board frontend:

1. **due_date** — exact date match, used to fetch a single day's tasks.
2. **status** — column filter (todo / in_progress / done).
3. **priority** — urgency filter (low / medium / high).
4. **tag** — case-insensitive match against ``Tag.name`` via the M2M
   ``tags`` relation, allowing the user to filter by a tag label.
"""

import django_filters

from .models import Task


class TaskFilter(django_filters.FilterSet):
    """
    Declarative filter set for ``Task`` list / search views.

    Usage examples (query-string parameters)::

        ?due_date=2026-07-12
        ?status=todo
        ?priority=high
        ?tag=bug
    """

    due_date = django_filters.DateFilter(
        field_name='due_date',
        lookup_expr='exact',
        help_text="Exact date match (YYYY-MM-DD).",
    )
    status = django_filters.CharFilter(
        field_name='status',
        lookup_expr='exact',
        help_text="Exact workflow status (todo, in_progress, done).",
    )
    priority = django_filters.CharFilter(
        field_name='priority',
        lookup_expr='exact',
        help_text="Exact priority level (low, medium, high).",
    )
    tag = django_filters.CharFilter(
        field_name='tags__name',
        lookup_expr='iexact',
        help_text="Case-insensitive tag name filter.",
    )

    class Meta:
        model = Task
        fields = ['due_date', 'status', 'priority', 'tag']
