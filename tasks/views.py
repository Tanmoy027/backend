"""
DRF ViewSets for the tasks app.

``TaskViewSet`` — full CRUD plus a custom ``bulk-reorder`` action that
handles drag-and-drop persistence in a single atomic request.

``TagViewSet`` — list + create only.  Tags are lightweight labels; we
don't expose update/delete at the API level (tags can be removed from
tasks, but the ``Tag`` rows themselves stay for autocomplete).
"""

from django.db import transaction
from rest_framework import mixins, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet, ModelViewSet

from .filters import TaskFilter
from .models import Tag, Task
from .serializers import BulkReorderItemSerializer, TagSerializer, TaskSerializer


class TaskViewSet(ModelViewSet):
    """
    CRUD endpoints for ``Task`` instances.

    Every query is scoped to the authenticated user via
    ``get_queryset``, so users can never see or modify each other's
    tasks.

    Extra action:
        PATCH /api/tasks/bulk-reorder/
            Atomically update (status, order) for a batch of task IDs.
    """

    serializer_class = TaskSerializer
    filterset_class = TaskFilter
    permission_classes = [IsAuthenticated]
    pagination_class = None
    search_fields = ['title', 'description']
    ordering_fields = ['order', 'created_at', 'due_date', 'priority']

    def get_queryset(self):
        """
        Return only the requesting user's tasks with tags pre-fetched
        to avoid N+1 queries on the nested ``TagSerializer``.
        """
        return (
            Task.objects
            .filter(owner=self.request.user)
            .prefetch_related('tags')
        )

    def perform_create(self, serializer) -> None:
        """
        Attach the authenticated user as owner.

        The serializer's ``create()`` also sets ``owner`` from
        ``context['request'].user``, but calling it here keeps the
        ViewSet contract explicit.
        """
        serializer.save(owner=self.request.user)

    # ------------------------------------------------------------------
    # Bulk reorder (drag-and-drop support)
    # ------------------------------------------------------------------

    @action(detail=False, methods=['patch'], url_path='bulk-reorder')
    def bulk_reorder(self, request):
        """
        Atomically reorder / re-status a batch of tasks.

        Expected payload — a JSON array::

            [
                {"id": 1, "status": "in_progress", "order": 0},
                {"id": 2, "status": "in_progress", "order": 1},
                {"id": 5, "status": "todo",        "order": 0}
            ]

        Validation:
            1. Each item must conform to ``BulkReorderItemSerializer``.
            2. Every referenced task ID must belong to ``request.user``.

        All updates run inside ``transaction.atomic()`` and use
        ``bulk_update`` for a single UPDATE query instead of N saves.
        """
        item_serializer = BulkReorderItemSerializer(
            data=request.data,
            many=True,
        )
        item_serializer.is_valid(raise_exception=True)
        items = item_serializer.validated_data

        # Map incoming IDs to their new (status, order) values.
        updates_map: dict[int, dict] = {
            item['id']: item for item in items
        }

        # Fetch all referenced tasks in one query and verify ownership.
        tasks = Task.objects.filter(
            id__in=updates_map.keys(),
            owner=request.user,
        )

        if tasks.count() != len(updates_map):
            return Response(
                {
                    'detail': (
                        'One or more task IDs were not found or do not '
                        'belong to the current user.'
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Apply the updates in-memory, then flush with a single
        # bulk_update call wrapped in an atomic transaction.
        with transaction.atomic():
            for task in tasks:
                payload = updates_map[task.id]
                task.status = payload['status']
                task.order = payload['order']

            Task.objects.bulk_update(tasks, fields=['status', 'order'])

        # Re-fetch with tags for a complete serialized response.
        updated_tasks = (
            Task.objects
            .filter(id__in=updates_map.keys())
            .prefetch_related('tags')
        )
        return Response(
            TaskSerializer(updated_tasks, many=True).data,
            status=status.HTTP_200_OK,
        )


class TagViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    GenericViewSet,
):
    """
    List and create tags.

    - **List (GET):**  Open to everyone (``AllowAny``) so the frontend's
      autocomplete can fetch tags without authentication.
    - **Create (POST):**  Restricted to authenticated users to prevent
      spam tag creation.
    """

    queryset = Tag.objects.all()
    serializer_class = TagSerializer

    def get_permissions(self):
        """
        Dynamic permission strategy:
        - ``list`` is public (AllowAny) for tag autocomplete.
        - ``create`` requires authentication.
        """
        if self.action == 'list':
            return [AllowAny()]
        return [IsAuthenticated()]
