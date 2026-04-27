from django import forms
from django.contrib.auth import get_user_model

from .models import Task, TaskComment


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["project", "title", "description", "assignee", "status", "priority", "due_date"]
        labels = {
            "project": "Project",
            "title": "Tiêu đề",
            "description": "Mô tả",
            "assignee": "Người phụ trách",
            "status": "Trạng thái",
            "priority": "Ưu tiên",
            "due_date": "Hạn xử lý",
        }
        widgets = {
            "project": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control", "autofocus": True}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 5}),
            "assignee": forms.Select(attrs={"class": "form-select"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "due_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assignee"].queryset = get_user_model().objects.order_by("username")
        self.fields["assignee"].required = False
        self.fields["due_date"].input_formats = ["%Y-%m-%d"]


class TaskCommentForm(forms.ModelForm):
    class Meta:
        model = TaskComment
        fields = ["body"]
        labels = {"body": "Bình luận"}
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Nhập cập nhật, vấn đề hoặc ghi chú cho task",
                }
            )
        }
