from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.projects.models import Project


class Task(models.Model):
    class Status(models.TextChoices):
        TODO = "todo", "Cần làm"
        IN_PROGRESS = "in_progress", "Đang làm"
        DONE = "done", "Hoàn tất"

    class Priority(models.TextChoices):
        LOW = "low", "Thấp"
        MEDIUM = "medium", "Trung bình"
        HIGH = "high", "Cao"

    project = models.ForeignKey(Project, verbose_name="Project", related_name="tasks", on_delete=models.CASCADE)
    title = models.CharField("Tiêu đề", max_length=240, db_index=True)
    description = models.TextField("Mô tả", blank=True)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Người phụ trách",
        related_name="assigned_tasks",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        db_index=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Người tạo",
        related_name="created_tasks",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    status = models.CharField("Trạng thái", max_length=20, choices=Status.choices, default=Status.TODO, db_index=True)
    priority = models.CharField("Ưu tiên", max_length=20, choices=Priority.choices, default=Priority.MEDIUM, db_index=True)
    due_date = models.DateField("Hạn xử lý", null=True, blank=True, db_index=True)
    created_at = models.DateTimeField("Ngày tạo", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField("Ngày cập nhật", auto_now=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["project", "status", "due_date"], name="task_project_status_due_idx"),
            models.Index(fields=["assignee", "status", "due_date"], name="task_assignee_status_due_idx"),
            models.Index(fields=["status", "due_date"], name="task_status_due_idx"),
            models.Index(fields=["priority", "due_date"], name="task_priority_due_idx"),
            models.Index(fields=["created_at"], name="task_created_idx"),
            models.Index(fields=["updated_at"], name="task_updated_idx"),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("tasks:task_detail", kwargs={"pk": self.pk})

    @classmethod
    def open_statuses(cls):
        return [cls.Status.TODO, cls.Status.IN_PROGRESS]

    @property
    def is_overdue(self):
        return self.due_date is not None and self.status in self.open_statuses() and self.due_date < timezone.localdate()


class TaskComment(models.Model):
    task = models.ForeignKey(Task, verbose_name="Task", related_name="comments", on_delete=models.CASCADE)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Người viết", on_delete=models.CASCADE)
    body = models.TextField("Nội dung")
    created_at = models.DateTimeField("Ngày tạo", auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(fields=["task", "created_at"], name="comment_task_created_idx"),
        ]

    def __str__(self):
        return f"Bình luận #{self.pk} cho {self.task_id}"
