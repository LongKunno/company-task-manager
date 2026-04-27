from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.urls import reverse
from django.utils import timezone
from django.views.generic import TemplateView

from apps.tasks.models import Task


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        raw_counts = Task.objects.values("status").annotate(total=Count("id"))
        counts_by_status = {row["status"]: row["total"] for row in raw_counts}
        today = timezone.localdate()
        overdue_queryset = Task.objects.filter(status__in=Task.open_statuses(), due_date__lt=today)

        status_icons = {
            Task.Status.TODO: "bi-circle",
            Task.Status.IN_PROGRESS: "bi-arrow-repeat",
            Task.Status.DONE: "bi-check2-circle",
        }
        total_tasks = sum(counts_by_status.values())

        context["total_tasks"] = total_tasks
        context["status_cards"] = [
            {
                "status": value,
                "label": label,
                "count": counts_by_status.get(value, 0),
                "url": f"{reverse('tasks:task_list')}?status={value}",
                "icon": status_icons.get(value, "bi-list-check"),
            }
            for value, label in Task.Status.choices
        ]
        context["overdue_count"] = overdue_queryset.count()
        context["overdue_tasks"] = overdue_queryset.select_related("project", "assignee").order_by("due_date", "id")[:10]
        context["overdue_url"] = f"{reverse('tasks:task_list')}?overdue=1"
        return context
