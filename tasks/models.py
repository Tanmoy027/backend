"""
Task & Tag models for the Kanban task manager.

Design decisions:
- Tag is a standalone model (not per-user) so tags can be shared/reused
  across users and discovered via autocomplete.
- Task.due_date is indexed because the frontend fetches tasks grouped by
  date on every board load; compound indexes on (due_date, status) and
  (owner, due_date) cover the two most common query patterns.
- Task.order stores the card's position within its status column so that
  the frontend can persist drag-and-drop ordering.
- ManyToManyField for tags keeps the relationship flexible — tasks can
  have zero or many tags and tags are created on-the-fly from the
  serializer layer.
"""

from django.conf import settings
from django.db import models


class Tag(models.Model):
    """
    A lightweight label that can be attached to any number of tasks.

    Tags are global (not scoped to a single user) so the autocomplete
    dropdown can offer previously-used tags to every team member.
    """

    name = models.CharField(
        max_length=50,
        unique=True,
        help_text="Short label, e.g. 'bug', 'design', 'urgent'.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self) -> str:
        return self.name


class Task(models.Model):
    """
    A single Kanban card.

    Each card lives in one of three status columns (todo → in_progress → done)
    and is assigned to a specific due_date so the board can be rendered as a
    date-grouped view.

    The ``order`` field determines the card's vertical position inside its
    column.  When the user drags a card, the frontend sends a bulk-reorder
    PATCH with the new (id, status, order) triples.
    """

    # ------------------------------------------------------------------
    # Enums
    # ------------------------------------------------------------------

    class Status(models.TextChoices):
        """
        Workflow stages.  Kept intentionally simple — three columns map
        directly to the visual board layout.
        """
        TODO = 'todo', 'To Do'
        IN_PROGRESS = 'in_progress', 'In Progress'
        DONE = 'done', 'Done'

    class Priority(models.TextChoices):
        """
        Visual urgency indicator rendered as a colored badge on each card.
        """
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'

    # ------------------------------------------------------------------
    # Fields
    # ------------------------------------------------------------------

    title = models.CharField(
        max_length=255,
        help_text="Short summary shown as the card heading.",
    )
    description = models.TextField(
        blank=True,
        default='',
        help_text="Optional rich-text body shown when the card is expanded.",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TODO,
        help_text="Current workflow column.",
    )
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        help_text="Visual urgency badge.",
    )
    due_date = models.DateField(
        db_index=True,
        help_text=(
            "The date this task is scheduled for.  Indexed because the "
            "board groups and filters tasks by date on every request."
        ),
    )
    tags = models.ManyToManyField(
        'Tag',
        blank=True,
        related_name='tasks',
        help_text="Zero or more labels for categorisation and filtering.",
    )
    order = models.IntegerField(
        default=0,
        help_text=(
            "Position within the status column.  Lower values appear first. "
            "Updated in bulk when the user drags cards."
        ),
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tasks',
        help_text="The user who owns (and can manage) this task.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ------------------------------------------------------------------
    # Meta
    # ------------------------------------------------------------------

    class Meta:
        ordering = ['order', '-created_at']
        indexes = [
            models.Index(
                fields=['due_date', 'status'],
                name='task_date_status_idx',
            ),
            models.Index(
                fields=['owner', 'due_date'],
                name='task_owner_date_idx',
            ),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.get_status_display()})"
