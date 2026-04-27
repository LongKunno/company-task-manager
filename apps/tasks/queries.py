from django.db import connection
from django.db.models import Case, IntegerField, Q, Value, When
from django.utils import timezone

from apps.common.sorting import apply_sorting

from .models import Task


TASK_SORT_FIELDS = {
    "title": "title",
    "project": "project__name",
    "assignee": "assignee__username",
    "status": "status",
    "priority": "priority",
    "due_date": "due_date",
    "created_at": "created_at",
    "updated_at": "updated_at",
}


def task_list_queryset(params):
    queryset = Task.objects.select_related("project", "assignee").all()
    q = params.get("q", "").strip()
    project = params.get("project", "")
    assignee = params.get("assignee", "")
    status = params.get("status", "")
    priority = params.get("priority", "")
    overdue = params.get("overdue", "")

    use_search_rank_sort = False
    if q:
        queryset, use_search_rank_sort = apply_task_keyword_search(queryset, q)
    if project.isdigit():
        queryset = queryset.filter(project_id=int(project))
    if assignee.isdigit():
        queryset = queryset.filter(assignee_id=int(assignee))
    if status in Task.Status.values:
        queryset = queryset.filter(status=status)
    if priority in Task.Priority.values:
        queryset = queryset.filter(priority=priority)
    if overdue == "1":
        queryset = queryset.filter(status__in=Task.open_statuses(), due_date__lt=timezone.localdate())

    if use_search_rank_sort and not params.get("sort"):
        queryset = queryset.order_by("-search_rank", "-created_at", "-id")
        return queryset, "relevance", "desc"

    queryset, current_sort, current_direction = apply_sorting(queryset, params, TASK_SORT_FIELDS, "-created_at")
    return queryset, current_sort, current_direction


def apply_task_keyword_search(queryset, keyword):
    search_condition = (
        Q(title__icontains=keyword)
        | Q(description__icontains=keyword)
        | Q(project__name__icontains=keyword)
        | Q(assignee__username__icontains=keyword)
    )
    queryset = queryset.filter(search_condition)

    if connection.vendor == "postgresql":
        queryset = queryset.annotate(
            search_rank=Case(
                When(title__istartswith=keyword, then=Value(5)),
                When(title__icontains=keyword, then=Value(4)),
                When(project__name__icontains=keyword, then=Value(3)),
                When(assignee__username__icontains=keyword, then=Value(2)),
                When(description__icontains=keyword, then=Value(1)),
                default=Value(0),
                output_field=IntegerField(),
            )
        )
        return queryset, True

    return queryset, False
