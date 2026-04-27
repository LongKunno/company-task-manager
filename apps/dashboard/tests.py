from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.projects.models import Project
from apps.tasks.models import Task


class DashboardTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="lead", password="pass12345")
        self.project = Project.objects.create(name="Internal")

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_dashboard_shows_status_and_overdue_counts(self):
        Task.objects.create(project=self.project, title="Todo", status=Task.Status.TODO)
        Task.objects.create(
            project=self.project,
            title="Late",
            status=Task.Status.IN_PROGRESS,
            due_date=timezone.localdate() - timedelta(days=1),
        )

        self.client.login(username="lead", password="pass12345")
        response = self.client.get(reverse("dashboard:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cần làm")
        self.assertContains(response, "Task quá hạn")
        self.assertContains(response, "Late")
