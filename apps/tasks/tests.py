from datetime import timedelta
from io import StringIO

from django.contrib.auth import authenticate, get_user_model
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.projects.models import Project

from .models import Task, TaskComment


class TaskTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username="lead", password="pass12345")
        self.member = User.objects.create_user(username="lan", password="pass12345")
        self.project = Project.objects.create(name="Internal")
        self.other_project = Project.objects.create(name="Other")

    def test_task_list_requires_login(self):
        response = self.client.get(reverse("tasks:task_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_create_task(self):
        self.client.login(username="lead", password="pass12345")
        response = self.client.post(
            reverse("tasks:task_create"),
            {
                "project": self.project.pk,
                "title": "Tối ưu dashboard",
                "description": "Aggregate theo status",
                "assignee": self.member.pk,
                "status": Task.Status.TODO,
                "priority": Task.Priority.HIGH,
                "due_date": timezone.localdate().isoformat(),
            },
        )

        self.assertEqual(response.status_code, 302)
        task = Task.objects.get(title="Tối ưu dashboard")
        self.assertEqual(task.created_by, self.user)
        self.assertEqual(task.assignee, self.member)

    def test_task_filter_search_matches_partial_text_and_invalid_sort_fallback(self):
        wanted = Task.objects.create(
            project=self.project,
            title="Fix filter",
            assignee=self.member,
            status=Task.Status.IN_PROGRESS,
            priority=Task.Priority.HIGH,
        )
        Task.objects.create(project=self.other_project, title="Write docs", status=Task.Status.TODO)
        self.client.login(username="lead", password="pass12345")

        response = self.client.get(
            reverse("tasks:task_list"),
            {
                "q": "x fil",
                "project": self.project.pk,
                "assignee": self.member.pk,
                "status": Task.Status.IN_PROGRESS,
                "sort": "not_allowed",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, wanted.title)
        self.assertNotContains(response, "Write docs")

    def test_task_list_supports_page_jump_and_page_size(self):
        for index in range(30):
            Task.objects.create(project=self.project, title=f"Task {index:02d}")
        self.client.login(username="lead", password="pass12345")

        response = self.client.get(
            reverse("tasks:task_list"),
            {"page": "2", "page_size": "10", "sort": "title", "direction": "asc"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(response.context["page_size"], 10)
        self.assertEqual(len(response.context["tasks"]), 10)
        self.assertContains(response, "Đến trang")

    def test_task_list_avoids_exact_count_query(self):
        for index in range(3):
            Task.objects.create(project=self.project, title=f"Task {index}")
        self.client.login(username="lead", password="pass12345")

        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(reverse("tasks:task_list"))

        self.assertEqual(response.status_code, 200)
        task_count_queries = [
            query["sql"]
            for query in captured
            if "COUNT(" in query["sql"].upper() and "TASKS_TASK" in query["sql"].upper()
        ]
        self.assertEqual(task_count_queries, [])

    def test_task_overdue_filter(self):
        overdue = Task.objects.create(
            project=self.project,
            title="Late task",
            status=Task.Status.IN_PROGRESS,
            due_date=timezone.localdate() - timedelta(days=1),
        )
        Task.objects.create(
            project=self.project,
            title="Done late task",
            status=Task.Status.DONE,
            due_date=timezone.localdate() - timedelta(days=1),
        )
        self.client.login(username="lead", password="pass12345")

        response = self.client.get(reverse("tasks:task_list"), {"overdue": "1"})

        self.assertContains(response, overdue.title)
        self.assertNotContains(response, "Done late task")

    def test_add_comment_to_task(self):
        task = Task.objects.create(project=self.project, title="Need context")
        self.client.login(username="lead", password="pass12345")

        response = self.client.post(reverse("tasks:task_detail", args=[task.pk]), {"body": "Đã cập nhật tiến độ."})

        self.assertEqual(response.status_code, 302)
        self.assertTrue(TaskComment.objects.filter(task=task, body="Đã cập nhật tiến độ.", author=self.user).exists())

    def test_empty_comment_shows_validation_error(self):
        task = Task.objects.create(project=self.project, title="Need context")
        self.client.login(username="lead", password="pass12345")

        response = self.client.post(reverse("tasks:task_detail", args=[task.pk]), {"body": ""})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(TaskComment.objects.filter(task=task).exists())

    def test_check_performance_command_runs(self):
        Task.objects.create(
            project=self.project,
            title="Performance check",
            assignee=self.member,
            status=Task.Status.TODO,
            priority=Task.Priority.MEDIUM,
            due_date=timezone.localdate(),
        )
        output = StringIO()

        call_command("check_performance", "--limit", "5", "--repeat", "1", stdout=output)

        text = output.getvalue()
        self.assertIn("task_filter_project_status_sort_due_date", text)
        self.assertIn("dashboard_status_counts", text)

    def test_seed_demo_sets_login_passwords(self):
        output = StringIO()

        call_command("seed_demo", stdout=output)

        self.assertIsNotNone(authenticate(username="lead", password="lead12345"))
        self.assertIsNotNone(authenticate(username="lan", password="demo12345"))
