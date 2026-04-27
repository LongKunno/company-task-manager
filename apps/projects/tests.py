from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Project


class ProjectTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="lead", password="pass12345")

    def test_project_list_requires_login(self):
        response = self.client.get(reverse("projects:project_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_create_project(self):
        self.client.login(username="lead", password="pass12345")
        response = self.client.post(
            reverse("projects:project_create"),
            {"name": "ERP nội bộ", "description": "Quản lý vận hành", "is_active": "on"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(Project.objects.filter(name="ERP nội bộ").exists())

    def test_project_search_filter_sort(self):
        Project.objects.create(name="Alpha", is_active=True)
        Project.objects.create(name="Beta", is_active=False)
        self.client.login(username="lead", password="pass12345")

        response = self.client.get(reverse("projects:project_list"), {"q": "alp", "active": "1", "sort": "name"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Alpha")
        self.assertNotContains(response, "Beta")

    def test_project_list_supports_page_links_and_page_size(self):
        for index in range(30):
            Project.objects.create(name=f"Project {index:02d}")
        self.client.login(username="lead", password="pass12345")

        response = self.client.get(
            reverse("projects:project_list"),
            {"page": "2", "page_size": "10", "sort": "name", "direction": "asc"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(response.context["page_size"], 10)
        self.assertContains(response, "Đến trang")
        self.assertContains(response, "Dòng/trang")

    def test_project_form_validation_error(self):
        self.client.login(username="lead", password="pass12345")
        response = self.client.post(reverse("projects:project_create"), {"name": ""})

        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context["form"], "name", "Trường này là bắt buộc.")
