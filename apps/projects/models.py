from django.db import models
from django.urls import reverse


class Project(models.Model):
    name = models.CharField("Tên project", max_length=200, db_index=True)
    description = models.TextField("Mô tả", blank=True)
    is_active = models.BooleanField("Đang hoạt động", default=True, db_index=True)
    created_at = models.DateTimeField("Ngày tạo", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField("Ngày cập nhật", auto_now=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["is_active", "created_at"], name="project_active_created_idx"),
            models.Index(fields=["name"], name="project_name_idx"),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("projects:project_detail", kwargs={"pk": self.pk})
