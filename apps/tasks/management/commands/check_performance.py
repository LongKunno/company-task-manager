from contextlib import nullcontext
from time import perf_counter

from django.core.management.base import BaseCommand
from django.db import connection
from django.db.models import Count
from django.utils import timezone

from apps.tasks.models import Task
from apps.tasks.queries import task_list_queryset


class Command(BaseCommand):
    help = "Đo nhanh các query chính cho task list và dashboard."

    LIST_TARGET_SECONDS = 1.0
    DASHBOARD_TARGET_SECONDS = 2.0

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=25, help="Số record lấy cho mỗi list scenario.")
        parser.add_argument("--repeat", type=int, default=3, help="Số lần lặp để lấy thời gian tốt nhất.")
        parser.add_argument("--keyword", default="", help="Keyword dùng cho scenario search.")
        parser.add_argument("--project-id", type=int, default=None, help="Project id dùng cho filter project.")
        parser.add_argument("--assignee-id", type=int, default=None, help="User id dùng cho filter assignee.")
        parser.add_argument("--include-count", action="store_true", help="Đo thêm COUNT(*) chính xác cho list scenario.")
        parser.add_argument("--explain", action="store_true", help="In EXPLAIN plan cho list query.")

    def handle(self, *args, **options):
        limit = options["limit"]
        repeat = max(options["repeat"], 1)
        project_id = options["project_id"] or self._first_value("project_id")
        assignee_id = options["assignee_id"] or self._first_value("assignee_id")
        keyword = options["keyword"] or self._default_keyword()

        total_tasks = Task.objects.count()
        self.stdout.write(f"Database: {connection.vendor}")
        self.stdout.write(f"Tổng task: {total_tasks}")
        self.stdout.write(f"Limit mỗi trang: {limit}; repeat: {repeat}")

        if total_tasks == 0:
            self.stdout.write(self.style.WARNING("Chưa có task. Chạy seed_demo hoặc seed_performance trước."))
            return

        scenarios = [
            self._list_scenario(
                "task_filter_project_status_sort_due_date",
                {"project": str(project_id or ""), "status": Task.Status.TODO, "sort": "due_date", "direction": "asc"},
                limit,
                options["include_count"],
            ),
            self._list_scenario(
                "task_filter_assignee_status_sort_due_date",
                {"assignee": str(assignee_id or ""), "status": Task.Status.IN_PROGRESS, "sort": "due_date", "direction": "asc"},
                limit,
                options["include_count"],
            ),
            self._list_scenario(
                "task_keyword_search",
                {"q": keyword},
                limit,
                options["include_count"],
            ),
            self._list_scenario(
                "task_sort_due_date",
                {"sort": "due_date", "direction": "asc"},
                limit,
                options["include_count"],
            ),
            self._dashboard_status_counts(),
            self._dashboard_overdue_count(),
        ]

        for scenario in scenarios:
            self._run_scenario(scenario, repeat, options["explain"])

    def _list_scenario(self, name, params, limit, include_count):
        queryset, _, _ = task_list_queryset(params)

        def run():
            count = queryset.count() if include_count else "skipped"
            rows = list(queryset[:limit])
            return count, len(rows)

        return {
            "name": name,
            "target": self.LIST_TARGET_SECONDS,
            "kind": "list",
            "queryset": queryset,
            "run": run,
        }

    def _dashboard_status_counts(self):
        def run():
            rows = list(Task.objects.values("status").annotate(total=Count("id")))
            return len(rows), sum(row["total"] for row in rows)

        return {
            "name": "dashboard_status_counts",
            "target": self.DASHBOARD_TARGET_SECONDS,
            "kind": "dashboard",
            "queryset": Task.objects.values("status").annotate(total=Count("id")),
            "run": run,
        }

    def _dashboard_overdue_count(self):
        queryset = Task.objects.filter(due_date__lt=timezone.localdate()).exclude(status=Task.Status.DONE)

        def run():
            return queryset.count(), None

        return {
            "name": "dashboard_overdue_count",
            "target": self.DASHBOARD_TARGET_SECONDS,
            "kind": "dashboard",
            "queryset": queryset,
            "run": run,
        }

    def _run_scenario(self, scenario, repeat, explain):
        timings = []
        result = None
        for _ in range(repeat):
            with self._query_debug_context():
                start = perf_counter()
                result = scenario["run"]()
                timings.append(perf_counter() - start)

        best = min(timings)
        status = "PASS" if best <= scenario["target"] else "SLOW"
        writer = self.stdout.write if status == "PASS" else lambda msg: self.stdout.write(self.style.WARNING(msg))
        writer(f"{status} {scenario['name']}: {best:.4f}s target<={scenario['target']:.1f}s result={result}")

        if explain:
            self.stdout.write(f"EXPLAIN {scenario['name']}:")
            try:
                self.stdout.write(scenario["queryset"].explain())
            except Exception as exc:  # pragma: no cover - backend-specific diagnostics.
                self.stdout.write(self.style.WARNING(f"Không lấy được EXPLAIN: {exc}"))

    def _first_value(self, field_name):
        return Task.objects.exclude(**{f"{field_name}__isnull": True}).order_by(field_name).values_list(field_name, flat=True).first()

    def _default_keyword(self):
        title = Task.objects.order_by("id").values_list("title", flat=True).first()
        if not title:
            return ""
        return title.split()[0]

    def _query_debug_context(self):
        if connection.vendor == "postgresql":
            return nullcontext()
        return nullcontext()
