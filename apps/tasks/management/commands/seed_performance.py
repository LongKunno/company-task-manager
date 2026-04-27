import random
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.projects.models import Project
from apps.tasks.models import Task


class Command(BaseCommand):
    help = "Seed dữ liệu lớn để kiểm tra list/filter/search/sort/dashboard."

    def add_arguments(self, parser):
        parser.add_argument("--tasks", type=int, default=1_000_000, help="Số task cần tạo.")
        parser.add_argument("--projects", type=int, default=100, help="Số project demo.")
        parser.add_argument("--users", type=int, default=50, help="Số user demo.")
        parser.add_argument("--batch-size", type=int, default=5000, help="Kích thước bulk insert.")
        parser.add_argument("--seed", type=int, default=42, help="Seed random deterministic.")
        parser.add_argument("--reset", action="store_true", help="Xóa dữ liệu performance cũ trước khi seed.")

    def handle(self, *args, **options):
        task_count = options["tasks"]
        project_count = options["projects"]
        user_count = options["users"]
        batch_size = options["batch_size"]
        rng = random.Random(options["seed"])
        User = get_user_model()

        if options["reset"]:
            self.stdout.write("Đang xóa dữ liệu performance cũ...")
            Task.objects.filter(title__startswith="Perf task").delete()
            Project.objects.filter(name__startswith="Perf project").delete()
            User.objects.filter(username__startswith="perf_user_").delete()

        users = self._ensure_users(User, user_count)
        projects = self._ensure_projects(project_count)
        today = timezone.localdate()
        statuses = list(Task.Status.values)
        priorities = list(Task.Priority.values)

        self.stdout.write(f"Đang tạo {task_count} task theo batch {batch_size}...")
        created = 0
        batch = []
        for index in range(task_count):
            project = projects[rng.randrange(len(projects))]
            assignee = users[rng.randrange(len(users))]
            due_offset = rng.randrange(-60, 120)
            batch.append(
                Task(
                    project=project,
                    title=f"Perf task {index:08d}",
                    description=f"Keyword perf dataset item {index:08d}",
                    assignee=assignee,
                    created_by=assignee,
                    status=statuses[rng.randrange(len(statuses))],
                    priority=priorities[rng.randrange(len(priorities))],
                    due_date=today + timedelta(days=due_offset),
                )
            )
            if len(batch) >= batch_size:
                self._flush(batch)
                created += len(batch)
                self.stdout.write(f"Đã tạo {created}/{task_count}")
                batch = []

        if batch:
            self._flush(batch)
            created += len(batch)

        self.stdout.write(self.style.SUCCESS(f"Seed performance hoàn tất: {created} task."))

    def _ensure_users(self, User, user_count):
        users = []
        for index in range(user_count):
            username = f"perf_user_{index:04d}"
            user, _ = User.objects.get_or_create(username=username, defaults={"email": f"{username}@example.com"})
            users.append(user)
        return users

    def _ensure_projects(self, project_count):
        projects = []
        for index in range(project_count):
            project, _ = Project.objects.get_or_create(
                name=f"Perf project {index:04d}",
                defaults={"description": "Performance seed project"},
            )
            projects.append(project)
        return projects

    @transaction.atomic
    def _flush(self, batch):
        Task.objects.bulk_create(batch, batch_size=len(batch))
