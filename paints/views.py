"""Классовые представления каталога произведений."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from collections_app.models import Collection
from gallery.utils import DataMixin
from .forms import PaintFilterForm, PaintForm, PaintYearSearchForm
from .models import Paint


SORT_FIELDS = {
    "year": ("year", "title", "pk"),
    "year_desc": ("-year", "title", "pk"),
    "title": ("title", "year", "pk"),
    "artist": ("artist", "year", "title", "pk"),
    "collection": ("collection__name", "year", "title", "pk"),
}


class PaintListView(DataMixin, ListView):
    """Показать каталог с поиском, фильтрами и пагинацией."""

    model = Paint
    template_name = "paints/paint_list.html"
    context_object_name = "paints"
    title_page = "Каталог произведений"
    allow_empty = True
    extra_context = {
        "page_description": "Поиск и просмотр произведений искусства.",
    }

    def get_queryset(self):
        # Подготавливаем и проверяем параметры GET-запроса.
        filter_data = self.request.GET.copy() if self.request.GET else None
        if filter_data is not None and "sort" not in filter_data:
            filter_data["sort"] = "year"
        self.filter_form = PaintFilterForm(filter_data)
        self.filter_valid = (
            self.filter_form.is_bound and self.filter_form.is_valid()
        )

        self.query = ""
        self.collection_name = ""
        self.first_year = None
        self.last_year = None
        self.sort = "year"

        if self.filter_valid:
            cleaned_data = self.filter_form.cleaned_data
            self.query = cleaned_data.get("q", "")
            self.collection_name = cleaned_data.get("collection", "")
            self.first_year = cleaned_data.get("min_year")
            self.last_year = cleaned_data.get("max_year")
            self.sort = cleaned_data.get("sort") or "year"

        paints = Paint.objects.active().search(self.query).select_related(
            "collection"
        )
        if self.collection_name:
            paints = paints.filter(
                collection__name__iexact=self.collection_name
            )
        if self.filter_valid:
            paints = paints.for_year_range(
                self.first_year,
                self.last_year,
            )

        paints = paints.exclude(title="")
        if self.sort not in SORT_FIELDS:
            self.sort = "year"

        return paints.annotate(
            collection_name=F("collection__name")
        ).order_by(*SORT_FIELDS[self.sort])

    def paginate_queryset(self, queryset, page_size):
        """Вернуть первую страницу при некорректном номере страницы."""
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page_number = self.request.GET.get(self.page_kwarg, 1)
        page_obj = paginator.get_page(page_number)
        return (
            paginator,
            page_obj,
            page_obj.object_list,
            page_obj.has_other_pages(),
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filter_error = ""
        if self.filter_form.is_bound and not self.filter_valid:
            filter_error = "Проверьте параметры фильтрации."

        return self.get_mixin_context(
            context,
            form=self.filter_form,
            collections=Collection.objects.order_by("name"),
            query=self.query,
            selected_collection=self.collection_name,
            min_year=self.first_year or "",
            max_year=self.last_year or "",
            sort=self.sort,
            error=filter_error,
            active_paints_count=Paint.objects.active().count(),
        )


class PaintDetailView(DataMixin, DetailView):
    """Показать подробную информацию о произведении по slug."""

    model = Paint
    template_name = "paints/paint_detail.html"
    context_object_name = "paint"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return Paint.objects.active().select_related(
            "collection",
            "collection__artist",
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Произведение: {self.object.title}",
        )


def paint_detail_by_id(request, paint_id):
    """Перенаправить старый адрес с ID на адрес со slug."""
    paint = get_object_or_404(Paint.objects.active(), pk=paint_id)
    return redirect(paint.get_absolute_url(), permanent=True)


def paint_search(request):
    """Найти произведения, созданные в указанном диапазоне лет."""
    form = PaintYearSearchForm(request.GET or None)
    form_valid = form.is_bound and form.is_valid()
    paints = Paint.objects.none()
    searched = False

    if form_valid:
        first_year = form.cleaned_data["min_year"]
        last_year = form.cleaned_data["max_year"]
        paints = Paint.objects.active().for_year_range(
            first_year,
            last_year,
        ).order_by("year", "title").values(
            "id", "title", "artist", "year", "slug"
        )
        searched = True

    return render(
        request,
        "paints/paint_search.html",
        {"form": form, "paints": paints, "searched": searched},
    )


class PaintCreateView(LoginRequiredMixin, DataMixin, CreateView):
    """Создать произведение через существующую ModelForm."""

    model = Paint
    form_class = PaintForm
    template_name = "paints/paint_form.html"
    context_object_name = "paint"
    title_page = "Добавление произведения"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        if not (
            request.user.is_superuser
            or request.user.has_perm("paints.manage_all_paints")
            or hasattr(request.user, "artist_profile")
        ):
            return redirect("users:profile")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Произведение добавлено в каталог.")
        return response

    def get_success_url(self):
        return self.object.get_absolute_url()


class PaintUpdateView(LoginRequiredMixin, DataMixin, UpdateView):
    """Изменить существующее произведение через ModelForm."""

    model = Paint
    form_class = PaintForm
    template_name = "paints/paint_form.html"
    context_object_name = "paint"
    pk_url_kwarg = "paint_id"
    title_page = "Редактирование произведения"

    def get_queryset(self):
        queryset = Paint.objects.active().select_related(
            "collection__artist"
        )
        user = self.request.user
        if user.is_superuser or user.has_perm("paints.manage_all_paints"):
            return queryset
        return queryset.filter(collection__artist__user=user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        # Сохраняем ссылку на прежний файл до обновления объекта.
        old_image = self.object.uploaded_image
        response = super().form_valid(form)

        if old_image and old_image.name != self.object.uploaded_image.name:
            old_image.delete(save=False)

        messages.success(self.request, "Изменения сохранены.")
        return response

    def get_success_url(self):
        return self.object.get_absolute_url()


@login_required
@require_http_methods(["GET", "POST"])
def paint_delete(request, paint_id):
    """Показать подтверждение и удалить произведение только через POST."""
    queryset = Paint.objects.select_related("collection__artist")
    if not (
        request.user.is_superuser
        or request.user.has_perm("paints.manage_all_paints")
    ):
        queryset = queryset.filter(collection__artist__user=request.user)
    paint = get_object_or_404(queryset, pk=paint_id)
    if request.method == "POST":
        if paint.uploaded_image:
            paint.uploaded_image.delete(save=False)
        paint.delete()
        messages.success(request, "Произведение удалено из каталога.")
        return redirect("paints:list")
    return render(
        request,
        "paints/paint_confirm_delete.html",
        {"paint": paint},
    )


@login_required
@require_http_methods(["GET", "POST"])
def paint_archive(request, paint_id):
    """Снять свою работу с учёта, сохранив запись в базе."""
    queryset = Paint.objects.select_related("collection__artist")
    if not (
        request.user.is_superuser
        or request.user.has_perm("paints.manage_all_paints")
    ):
        queryset = queryset.filter(collection__artist__user=request.user)
    paint = get_object_or_404(
        queryset.active(),
        pk=paint_id,
    )

    if request.method == "POST":
        paint.status = Paint.STATUS_ARCHIVED
        paint.save(update_fields=["status"])
        messages.success(
            request,
            "Произведение снято с учёта и перемещено в архив.",
        )
        return redirect("paints:list")

    return render(
        request,
        "paints/paint_confirm_archive.html",
        {"paint": paint},
    )
