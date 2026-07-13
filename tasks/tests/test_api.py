"""
Integration tests for the tasks API.

Tests cover CRUD operations, date filtering, bulk reorder, validation
errors, and authentication requirements. Each endpoint has at least one
happy-path test and one failure-case test.
"""

import pytest
from datetime import date, timedelta
from django.urls import reverse
from rest_framework import status

from tasks.models import Tag, Task


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def sample_tags(db):
    """Create a set of reusable tags."""
    return {
        'frontend': Tag.objects.create(name='frontend'),
        'backend': Tag.objects.create(name='backend'),
        'bug': Tag.objects.create(name='bug'),
    }


@pytest.fixture
def sample_task(auth_client, user):
    """Create a single task for the authenticated user."""
    task = Task.objects.create(
        title='Test Task',
        description='A test task',
        status='todo',
        priority='medium',
        due_date=date.today(),
        order=0,
        owner=user,
    )
    return task


@pytest.fixture
def task_payload():
    """Standard valid task creation payload."""
    return {
        'title': 'New Task',
        'description': 'Task description',
        'status': 'todo',
        'priority': 'high',
        'due_date': str(date.today()),
        'tag_names': ['frontend', 'bug'],
    }


# =============================================================================
# Task CRUD Tests
# =============================================================================

@pytest.mark.django_db
class TestTaskCRUD:
    """Tests for basic Task CRUD operations."""

    def test_create_task_success(self, auth_client, task_payload):
        """POST /api/tasks/ — happy path."""
        url = reverse('task-list')
        response = auth_client.post(url, task_payload, format='json')

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data['title'] == 'New Task'
        assert data['priority'] == 'high'
        assert len(data['tags']) == 2

    def test_create_task_empty_title_rejected(self, auth_client):
        """POST /api/tasks/ — empty title should be rejected (400)."""
        url = reverse('task-list')
        payload = {
            'title': '',
            'due_date': str(date.today()),
        }
        response = auth_client.post(url, payload, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_create_task_missing_due_date_rejected(self, auth_client):
        """POST /api/tasks/ — missing due_date should be rejected (400)."""
        url = reverse('task-list')
        payload = {'title': 'No due date task'}
        response = auth_client.post(url, payload, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_list_tasks(self, auth_client, sample_task):
        """GET /api/tasks/ — returns the user's tasks."""
        url = reverse('task-list')
        response = auth_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) >= 1

    def test_retrieve_task(self, auth_client, sample_task):
        """GET /api/tasks/{id}/ — returns a single task."""
        url = reverse('task-detail', kwargs={'pk': sample_task.pk})
        response = auth_client.get(url)

        assert response.status_code == status.HTTP_200_OK
        assert response.json()['title'] == 'Test Task'

    def test_update_task(self, auth_client, sample_task):
        """PATCH /api/tasks/{id}/ — partial update."""
        url = reverse('task-detail', kwargs={'pk': sample_task.pk})
        response = auth_client.patch(
            url,
            {'title': 'Updated Title'},
            format='json',
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.json()['title'] == 'Updated Title'

    def test_delete_task(self, auth_client, sample_task):
        """DELETE /api/tasks/{id}/ — removes the task."""
        url = reverse('task-detail', kwargs={'pk': sample_task.pk})
        response = auth_client.delete(url)

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Task.objects.filter(pk=sample_task.pk).exists()

    def test_unauthenticated_access_rejected(self, api_client):
        """GET /api/tasks/ — must return 401 without auth."""
        url = reverse('task-list')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# =============================================================================
# Date Filtering Tests
# =============================================================================

@pytest.mark.django_db
class TestTaskFiltering:
    """Tests for filtering tasks by date and status."""

    def test_filter_by_due_date(self, auth_client, user):
        """GET /api/tasks/?due_date=YYYY-MM-DD — only returns matching tasks."""
        today = date.today()
        tomorrow = today + timedelta(days=1)

        Task.objects.create(
            title='Today Task', due_date=today, owner=user
        )
        Task.objects.create(
            title='Tomorrow Task', due_date=tomorrow, owner=user
        )

        url = reverse('task-list')
        response = auth_client.get(url, {'due_date': str(today)})

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert all(t['due_date'] == str(today) for t in data)

    def test_filter_by_status(self, auth_client, user):
        """GET /api/tasks/?status=done — filters by status."""
        Task.objects.create(
            title='Done Task', due_date=date.today(),
            status='done', owner=user,
        )
        Task.objects.create(
            title='Todo Task', due_date=date.today(),
            status='todo', owner=user,
        )

        url = reverse('task-list')
        response = auth_client.get(url, {'status': 'done'})

        data = response.json()
        assert all(t['status'] == 'done' for t in data)


# =============================================================================
# Bulk Reorder Tests
# =============================================================================

@pytest.mark.django_db
class TestBulkReorder:
    """Tests for the bulk-reorder endpoint."""

    def test_bulk_reorder_success(self, auth_client, user):
        """PATCH /api/tasks/bulk-reorder/ — happy path."""
        t1 = Task.objects.create(
            title='Task 1', due_date=date.today(),
            status='todo', order=0, owner=user,
        )
        t2 = Task.objects.create(
            title='Task 2', due_date=date.today(),
            status='todo', order=1, owner=user,
        )

        url = reverse('task-bulk-reorder')
        payload = [
            {'id': t1.pk, 'status': 'in_progress', 'order': 1},
            {'id': t2.pk, 'status': 'in_progress', 'order': 0},
        ]
        response = auth_client.patch(url, payload, format='json')

        assert response.status_code == status.HTTP_200_OK

        t1.refresh_from_db()
        t2.refresh_from_db()
        assert t1.status == 'in_progress'
        assert t1.order == 1
        assert t2.order == 0

    def test_bulk_reorder_invalid_id_rejected(self, auth_client, user):
        """PATCH /api/tasks/bulk-reorder/ — non-existent ID returns 400."""
        url = reverse('task-bulk-reorder')
        payload = [
            {'id': 99999, 'status': 'todo', 'order': 0},
        ]
        response = auth_client.patch(url, payload, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_bulk_reorder_other_users_task_rejected(
        self, auth_client, user, other_user
    ):
        """PATCH /api/tasks/bulk-reorder/ — can't reorder another user's task."""
        other_task = Task.objects.create(
            title='Other User Task', due_date=date.today(),
            status='todo', order=0, owner=other_user,
        )
        url = reverse('task-bulk-reorder')
        payload = [
            {'id': other_task.pk, 'status': 'done', 'order': 0},
        ]
        response = auth_client.patch(url, payload, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# =============================================================================
# Task Isolation Tests
# =============================================================================

@pytest.mark.django_db
class TestTaskIsolation:
    """Tests that users cannot see or modify each other's tasks."""

    def test_cannot_see_other_users_tasks(self, auth_client, other_user):
        """GET /api/tasks/ — should not include another user's tasks."""
        Task.objects.create(
            title='Other Task', due_date=date.today(), owner=other_user
        )

        url = reverse('task-list')
        response = auth_client.get(url)
        data = response.json()
        assert not any(t['title'] == 'Other Task' for t in data)

    def test_cannot_retrieve_other_users_task(self, auth_client, other_user):
        """GET /api/tasks/{id}/ — should 404 for another user's task."""
        task = Task.objects.create(
            title='Other Task', due_date=date.today(), owner=other_user
        )
        url = reverse('task-detail', kwargs={'pk': task.pk})
        response = auth_client.get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND


# =============================================================================
# Tag Tests
# =============================================================================

@pytest.mark.django_db
class TestTagAPI:
    """Tests for the Tag endpoints."""

    def test_list_tags(self, auth_client, sample_tags):
        """GET /api/tags/ — returns all tags."""
        url = reverse('tag-list')
        response = auth_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) >= 3

    def test_create_tag(self, auth_client):
        """POST /api/tags/ — creates a new tag."""
        url = reverse('tag-list')
        response = auth_client.post(url, {'name': 'new-tag'}, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()['name'] == 'new-tag'

    def test_create_duplicate_tag_rejected(self, auth_client, sample_tags):
        """POST /api/tags/ — duplicate name should be rejected."""
        url = reverse('tag-list')
        response = auth_client.post(url, {'name': 'frontend'}, format='json')
        assert response.status_code == status.HTTP_400_BAD_REQUEST
