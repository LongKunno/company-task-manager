from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.common.pagination import PAGE_SIZE_CHOICES, get_page_size, query_params_without
from apps.common.sorting import apply_sorting, build_sort_urls, querystring_without

from .forms import ProjectForm
from .models import Project


PROJECT_SORT_FIELDS = {
    "name": "name",
    "created_at": "created_at",
    "updated_at": "updated_at",
}


class ProjectListView(LoginRequiredMixin, ListView):
    model = Project
    template_name = "projects/project_list.html"
    context_object_name = "projects"
    paginate_by = settings.TASK_MANAGER_PAGE_SIZE

    def get_paginate_by(self, queryset):
        self.page_size = get_page_size(self.request.GET, settings.TASK_MANAGER_PAGE_SIZE)
        return self.page_size

    def get_queryset(self):
        queryset = Project.objects.all()
        q = self.request.GET.get("q", "").strip()
        active = self.request.GET.get("active", "")

        if q:
            queryset = queryset.filter(Q(name__icontains=q) | Q(description__icontains=q))
        if active in {"1", "0"}:
            queryset = queryset.filter(is_active=active == "1")

        queryset, self.current_sort, self.current_direction = apply_sorting(
            queryset,
            self.request.GET,
            PROJECT_SORT_FIELDS,
            "-created_at",
        )
        return queryset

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
        context["page_range"] = context["page_obj"].paginator.get_elided_page_range(
            context["page_obj"].number,
            on_each_side=1,
            on_ends=1,
        )
        context["sort_urls"] = build_sort_urls(
            self.request.GET,
            PROJECT_SORT_FIELDS,
            self.current_sort,
            self.current_direction,
        )
        return context


class ProjectDetailView(LoginRequiredMixin, DetailView):
    model = Project
    template_name = "projects/project_detail.html"
    context_object_name = "project"


class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/project_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Đã tạo project.")
        return super().form_valid(form)


class ProjectUpdateView(LoginRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/project_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Đã cập nhật project.")
        return super().form_valid(form)


class ProjectDeleteView(LoginRequiredMixin, DeleteView):
    model = Project
    template_name = "projects/project_confirm_delete.html"
    success_url = reverse_lazy("projects:project_list")

    def form_valid(self, form):
        messages.success(self.request, "Đã xóa project.")
        return super().form_valid(form)
