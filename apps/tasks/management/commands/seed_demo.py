from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.projects.models import Project
from apps.tasks.models import Task, TaskComment


class Command(BaseCommand):
    help = "Seed dữ liệu demo nhỏ cho local/dev."

    def handle(self, *args, **options):
        User = get_user_model()
        lead, _ = User.objects.get_or_create(username="lead", defaults={"email": "lead@example.com"})
        lead.set_password("lead12345")
        lead.save(update_fields=["password"])

        members = []
        for username in ["lan", "minh", "huy"]:
            user, _ = User.objects.get_or_create(username=username, defaults={"email": f"{username}@example.com"})
            user.set_password("demo12345")
            user.save(update_fields=["password"])
            members.append(user)

        project, _ = Project.objects.get_or_create(
            name="Nền tảng nội bộ",
            defaults={"description": "Project demo cho company-task-manager"},
        )

        today = timezone.localdate()
        tasks = [
            ("Thiết kế schema task", members[0], Task.Status.DONE, Task.Priority.HIGH, today - timedelta(days=2)),
            ("Tối ưu filter task", members[1], Task.Status.IN_PROGRESS, Task.Priority.HIGH, today - timedelta(days=1)),
            ("Viết dashboard overdue", members[2], Task.Status.TODO, Task.Priority.MEDIUM, today + timedelta(days=3)),
            ("Kiểm tra Docker setup", lead, Task.Status.TODO, Task.Priority.MEDIUM, today + timedelta(days=5)),
        ]

        created = 0
        for title, assignee, status, priority, due_date in tasks:
            task, was_created = Task.objects.get_or_create(
                project=project,
                title=title,
                defaults={
                    "description": f"Dữ liệu demo: {title}",
                    "assignee": assignee,
                    "created_by": lead,
                    "status": status,
                    "priority": priority,
                    "due_date": due_date,
                },
            )
            if was_created:
                TaskComment.objects.create(task=task, author=lead, body="Comment demo ban đầu.")
                created += 1

        self.stdout.write(self.style.SUCCESS(f"Seed demo hoàn tất. Tạo mới {created} task. Login demo: lead / lead12345"))
