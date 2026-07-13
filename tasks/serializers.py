"""
DRF serializers for the tasks app.

Tag handling strategy
---------------------
Tags are stored as ``Tag`` model instances, but the API presents them
differently on read vs. write:

* **Read (GET):** Each tag is serialized as ``{id, name}`` via the nested
  ``TagSerializer`` so the frontend has both the display label and a
  stable identifier.
* **Write (POST / PUT / PATCH):** The client sends a flat list of tag
  name strings in the ``tag_names`` field.  The serializer calls
  ``Tag.objects.get_or_create`` for each name, which means new tags are
  created on-the-fly — no separate "create tag" step is needed.

This dual-field pattern (``tags`` for output, ``tag_names`` for input)
keeps the contract intuitive for frontend developers.
"""

from rest_framework import serializers

from .models import Tag, Task


class TagSerializer(serializers.ModelSerializer):
    """
    Serialize a ``Tag`` instance.

    Used both as a standalone endpoint serializer and as a nested
    read-only representation inside ``TaskSerializer``.
    """

    class Meta:
        model = Tag
        fields = ['id', 'name']
        read_only_fields = ['id']


class TaskSerializer(serializers.ModelSerializer):
    """
    Full CRUD serializer for the ``Task`` model.

    Read representation includes nested tag objects; write representation
    accepts a ``tag_names`` list of plain strings.
    """

    # READ — nested tag objects [{id, name}, ...]
    tags = TagSerializer(many=True, read_only=True)

    # WRITE — flat list of tag name strings ["bug", "urgent", ...]
    tag_names = serializers.ListField(
        child=serializers.CharField(max_length=50),
        write_only=True,
        required=False,
        default=list,
        help_text="List of tag name strings.  Tags are created if they don't exist.",
    )

    class Meta:
        model = Task
        fields = [
            'id',
            'title',
            'description',
            'status',
            'priority',
            'due_date',
            'tags',
            'tag_names',
            'order',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_title(self, value: str) -> str:
        """Reject blank / whitespace-only titles."""
        if not value or not value.strip():
            raise serializers.ValidationError(
                "Title cannot be empty or blank."
            )
        return value.strip()

    def validate_due_date(self, value):
        """Ensure due_date is explicitly provided (it's required)."""
        if value is None:
            raise serializers.ValidationError(
                "A due date is required for every task."
            )
        return value

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _sync_tags(task: Task, tag_names: list[str]) -> None:
        """
        Reconcile the task's tag set with the incoming list of names.

        Uses ``get_or_create`` so unknown tag names automatically become
        new ``Tag`` rows — the user never has to pre-create tags.
        """
        tags = []
        for name in tag_names:
            tag, _created = Tag.objects.get_or_create(
                name__iexact=name,
                defaults={'name': name},
            )
            tags.append(tag)
        task.tags.set(tags)

    # ------------------------------------------------------------------
    # Create / Update
    # ------------------------------------------------------------------

    def create(self, validated_data: dict) -> Task:
        """
        Create a new task, auto-assigning the authenticated user as owner.

        Tag names are popped before ``Task.objects.create`` because Django
        cannot set M2M relations until the row has a primary key.
        """
        tag_names = validated_data.pop('tag_names', [])
        validated_data['owner'] = self.context['request'].user
        task = Task.objects.create(**validated_data)
        self._sync_tags(task, tag_names)
        return task

    def update(self, instance: Task, validated_data: dict) -> Task:
        """
        Update an existing task, including its tag set.

        If ``tag_names`` is present in the payload the tag set is fully
        replaced (clear + re-add).  Omitting the field leaves tags
        unchanged, which is the expected PATCH behaviour.
        """
        tag_names = validated_data.pop('tag_names', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if tag_names is not None:
            self._sync_tags(instance, tag_names)

        return instance


class BulkReorderItemSerializer(serializers.Serializer):
    """
    Schema for a single item in the bulk-reorder payload.

    The frontend sends an array of these after a drag-and-drop gesture
    so that every affected card's status and position are updated in a
    single atomic request.

    Fields:
        id:     Primary key of the task being moved.
        status: The status column the card was dropped into.
        order:  The card's new vertical position (0-indexed from top).
    """

    id = serializers.IntegerField(
        help_text="Primary key of the task to reorder.",
    )
    status = serializers.ChoiceField(
        choices=Task.Status.choices,
        help_text="Target status column after the drop.",
    )
    order = serializers.IntegerField(
        help_text="New zero-based position within the column.",
    )
