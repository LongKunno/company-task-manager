from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.common.pagination import PAGE_SIZE_CHOICES, CountlessPaginator, get_page_size, query_params_without
from apps.common.sorting import build_sort_urls, querystring_without
from apps.projects.models import Project

from .forms import TaskCommentForm, TaskForm
from .models import Task
from .queries import TASK_SORT_FIELDS, task_list_queryset


class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = "tasks/task_list.html"
    context_object_name = "tasks"
    paginate_by = settings.TASK_MANAGER_PAGE_SIZE

    def get_queryset(self):
        queryset, self.current_sort, self.current_direction = task_list_queryset(self.request.GET)
        return queryset

    def get_paginate_by(self, queryset):
        self.page_size = get_page_size(self.request.GET, settings.TASK_MANAGER_PAGE_SIZE)
        return self.page_size

    def paginate_queryset(self, queryset, page_size):
        paginator = CountlessPaginator(queryset, page_size)
        page_obj = paginator.page(self.request.GET.get(self.page_kwarg))
        return paginator, page_obj, page_obj.object_list, page_obj.has_other_pages()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filters"] = self.request.GET
        context["querystring"] = querystring_without(self.request.GET, "page")
        context["sort"] = self.current_sort
        context["direction"] = self.current_direction
        context["page_size"] = getattr(self, "page_size", settings.TASK_MANAGER_PAGE_SIZE)
        context["page_size_choices"] = PAGE_SIZE_CHOICES
        context["pagination_hidden_params"] = query_params_without(self.request.GET, "page")
        context["pagination_size_hidden_params"] = query_params_without(self.request.GET, "page", "page_size")
        context["sort_urls"] = build_sort_urls(
            self.request.GET,
            TASK_SORT_FIELDS,
            self.current_sort,
            self.current_direction,
        )
        context["projects"] = Project.objects.order_by("name")
        context["assignees"] = get_user_model().objects.order_by("username")
        context["status_choices"] = Task.Status.choices
        context["priority_choices"] = Task.Priority.choices
        context["selected_project"] = self.request.GET.get("project", "")
        context["selected_assignee"] = self.request.GET.get("assignee", "")
        context["selected_status"] = self.request.GET.get("status", "")
        context["selected_priority"] = self.request.GET.get("priority", "")
        context["selected_project_name"] = ""
        context["selected_assignee_name"] = ""
        context["selected_status_label"] = dict(Task.Status.choices).get(context["selected_status"], "")
        context["selected_priority_label"] = dict(Task.Priority.choices).get(context["selected_priority"], "")
        if context["selected_project"].isdigit():
            context["selected_project_name"] = (
                Project.objects.filter(pk=int(context["selected_project"])).values_list("name", flat=True).first() or ""
            )
        if context["selected_assignee"].isdigit():
            context["selected_assignee_name"] = (
                get_user_model().objects.filter(pk=int(context["selected_assignee"])).values_list("username", flat=True).first() or ""
            )
        return context


class TaskDetailView(LoginRequiredMixin, DetailView):
    model = Task
    template_name = "tasks/task_detail.html"
    context_object_name = "task"
    queryset = Task.objects.select_related("project", "assignee", "created_by").prefetch_related("comments__author")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("comment_form", TaskCommentForm())
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = TaskCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.task = self.object
            comment.author = request.user
            comment.save()
            messages.success(request, "Đã thêm bình luận.")
            return HttpResponseRedirect(self.object.get_absolute_url())
        return self.render_to_response(self.get_context_data(comment_form=form))


class TaskCreateView(LoginRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = "tasks/task_form.html"

    def get_initial(self):
        initial = super().get_initial()
        project = self.request.GET.get("project")
        if project and project.isdigit():
            initial["project"] = int(project)
        return initial

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, "Đã tạo task.")
        return super().form_valid(form)


class TaskUpdateView(LoginRequiredMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = "tasks/task_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Đã cập nhật task.")
        return super().form_valid(form)


class TaskDeleteView(LoginRequiredMixin, DeleteView):
    model = Task
    template_name = "tasks/task_confirm_delete.html"
    success_url = reverse_lazy("tasks:task_list")

    def form_valid(self, form):
        messages.success(self.request, "Đã xóa task.")
        return super().form_valid(form)
