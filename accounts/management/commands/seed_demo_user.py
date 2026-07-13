"""
Management command to seed a demo user and sample task data.

Usage:
    python manage.py seed_demo_user

Environment variables (optional):
    DEMO_USER_EMAIL    – Email for the demo account (default: demo@example.com)
    DEMO_USER_PASSWORD – Password for the demo account (default: demo1234)

This command is **idempotent**: re-running it will update the existing demo
user's password and skip tasks/tags that already exist.
"""

import os
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User


class Command(BaseCommand):
    help = "Seed a demo user with sample tasks and tags for development."

    def handle(self, *args, **options):
        # ------------------------------------------------------------------ #
        # 1. Create or update the demo user
        # ------------------------------------------------------------------ #
        email = os.environ.get("DEMO_USER_EMAIL", "demo@example.com")
        password = os.environ.get("DEMO_USER_PASSWORD", "demo1234")

        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                "first_name": "Demo",
                "last_name": "User",
            },
        )

        if created:
            user.set_password(password)
            user.save()
            self.stdout.write(
                self.style.SUCCESS(f"Demo user created: {email}")
            )
        else:
            user.set_password(password)
            user.save(update_fields=["password"])
            self.stdout.write(
                self.style.WARNING(
                    "Demo user already exists, password updated."
                )
            )

        # ------------------------------------------------------------------ #
        # 2. Create sample tags and tasks (requires the tasks app)
        # ------------------------------------------------------------------ #
        try:
            from tasks.models import Tag, Task  # noqa: WPS433
        except ImportError:
            self.stdout.write(
                self.style.NOTICE(
                    "tasks app not installed — skipping sample data."
                )
            )
            return

        # --- Tags ---
        tag_names = ["frontend", "backend", "bug", "feature"]
        tags = {}
        for name in tag_names:
            tag, tag_created = Tag.objects.get_or_create(name=name)
            tags[name] = tag
            if tag_created:
                self.stdout.write(self.style.SUCCESS(f"  Tag created: {name}"))

        # --- Dates relative to today ---
        today = timezone.now().date()
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)
        next_week = today + timedelta(days=7)

        # --- Sample tasks ---
        sample_tasks = [
            {
                "title": "Fix login page CSS glitch",
                "description": "The login button overflows on mobile viewports.",
                "status": "todo",
                "priority": "high",
                "due_date": tomorrow,
                "tags": ["frontend", "bug"],
            },
            {
                "title": "Set up CI/CD pipeline",
                "description": "Configure GitHub Actions for automated testing and deployment.",
                "status": "todo",
                "priority": "medium",
                "due_date": next_week,
                "tags": ["backend", "feature"],
            },
            {
                "title": "Implement JWT refresh logic",
                "description": "Silently refresh access tokens before they expire.",
                "status": "in_progress",
                "priority": "high",
                "due_date": today,
                "tags": ["backend", "feature"],
            },
            {
                "title": "Design dashboard wireframe",
                "description": "Create lo-fi wireframes for the main dashboard view.",
                "status": "in_progress",
                "priority": "low",
                "due_date": tomorrow,
                "tags": ["frontend", "feature"],
            },
            {
                "title": "Resolve 500 error on task delete",
                "description": "Server crashes when deleting a task with active annotations.",
                "status": "in_progress",
                "priority": "high",
                "due_date": yesterday,
                "tags": ["backend", "bug"],
            },
            {
                "title": "Add user avatar upload",
                "description": "Allow users to upload and crop a profile picture.",
                "status": "done",
                "priority": "medium",
                "due_date": yesterday,
                "tags": ["frontend", "feature"],
            },
            {
                "title": "Write unit tests for auth views",
                "description": "Cover registration, login, and token refresh endpoints.",
                "status": "done",
                "priority": "medium",
                "due_date": yesterday,
                "tags": ["backend"],
            },
            {
                "title": "Fix broken pagination on task list",
                "description": "Page 2+ returns duplicate results due to missing ordering.",
                "status": "done",
                "priority": "low",
                "due_date": yesterday,
                "tags": ["backend", "bug"],
            },
        ]

        tasks_created = 0
        for task_data in sample_tasks:
            tag_list = task_data.pop("tags")
            task, task_created = Task.objects.get_or_create(
                title=task_data["title"],
                owner=user,
                defaults=task_data,
            )
            if task_created:
                task.tags.set([tags[t] for t in tag_list])
                tasks_created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"  {tasks_created} sample task(s) created "
                f"({len(sample_tasks) - tasks_created} already existed)."
            )
        )

        self.stdout.write(self.style.SUCCESS("\nDemo seeding complete!"))
