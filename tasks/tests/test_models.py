"""
Model validation tests for the tasks app.

Tests cover Task and Tag model constraints, choices, and field behavior.
"""

import pytest
from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError

from tasks.models import Tag, Task


@pytest.mark.django_db
class TestTagModel:
    """Tests for the Tag model."""

    def test_tag_creation(self):
        """Tag can be created with a name."""
        tag = Tag.objects.create(name='test-tag')
        assert str(tag) == 'test-tag'

    def test_tag_name_unique(self):
        """Duplicate tag names raise IntegrityError."""
        Tag.objects.create(name='unique-tag')
        with pytest.raises(IntegrityError):
            Tag.objects.create(name='unique-tag')

    def test_tag_ordering(self):
        """Tags are ordered alphabetically by name."""
        Tag.objects.create(name='zebra')
        Tag.objects.create(name='apple')
        Tag.objects.create(name='mango')

        names = list(Tag.objects.values_list('name', flat=True))
        assert names == ['apple', 'mango', 'zebra']


@pytest.mark.django_db
class TestTaskModel:
    """Tests for the Task model."""

    def test_task_creation(self, user):
        """Task can be created with required fields."""
        task = Task.objects.create(
            title='Test Task',
            due_date=date.today(),
            owner=user,
        )
        assert str(task) == 'Test Task (To Do)'
        assert task.status == 'todo'  # default
        assert task.priority == 'medium'  # default
        assert task.order == 0  # default

    def test_task_status_choices(self, user):
        """Task status must be one of the defined choices."""
        task = Task(
            title='Test', due_date=date.today(), owner=user,
            status='invalid_status',
        )
        with pytest.raises(ValidationError):
            task.full_clean()

    def test_task_priority_choices(self, user):
        """Task priority must be one of the defined choices."""
        task = Task(
            title='Test', due_date=date.today(), owner=user,
            priority='invalid_priority',
        )
        with pytest.raises(ValidationError):
            task.full_clean()

    def test_task_empty_title_rejected(self, user):
        """Task with empty title fails validation."""
        task = Task(
            title='', due_date=date.today(), owner=user,
        )
        with pytest.raises(ValidationError):
            task.full_clean()

    def test_task_tags_m2m(self, user):
        """Tasks can have multiple tags via M2M relationship."""
        task = Task.objects.create(
            title='Tagged Task', due_date=date.today(), owner=user,
        )
        tag1 = Tag.objects.create(name='tag1')
        tag2 = Tag.objects.create(name='tag2')

        task.tags.add(tag1, tag2)
        assert task.tags.count() == 2

    def test_task_can_have_no_tags(self, user):
        """A task with zero tags is valid."""
        task = Task.objects.create(
            title='No Tags Task', due_date=date.today(), owner=user,
        )
        assert task.tags.count() == 0

    def test_task_ordering(self, user):
        """Tasks are ordered by (order ASC, created_at DESC)."""
        t1 = Task.objects.create(
            title='First', due_date=date.today(), owner=user, order=1,
        )
        t2 = Task.objects.create(
            title='Second', due_date=date.today(), owner=user, order=0,
        )

        tasks = list(Task.objects.filter(owner=user))
        assert tasks[0].pk == t2.pk  # order=0 comes first
        assert tasks[1].pk == t1.pk  # order=1 comes second
