from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count, Max, Min, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from artists_app.models import Artist
from gallery.utils import DataMixin
from paints.models import Paint
from .forms import CollectionForm
from .models import Collection


def can_manage_all(user):
    return user.is_superuser or user.has_perm(
        "collections_app.manage_all_collections"
    )


def user_artist(user):
    return Artist.objects.filter(user=user).first()


class CollectionListView(DataMixin, ListView):
    model = Collection
    template_name = "collections/collection_list.html"
    context_object_name = "collections"
    title_page = "Галерейные коллекции"

    def get_queryset(self):
        return Collection.objects.select_related("artist").annotate(
            paints_count=Count(
                "paints",
                filter=Q(paints__status=Paint.STATUS_ACTIVE),
            )
        ).order_by("name")


class CollectionDetailView(DataMixin, DetailView):
    model = Collection
    template_name = "collections/collection_detail.html"
    context_object_name = "collection"
    pk_url_kwarg = "collection_id"

    def get_queryset(self):
        return Collection.objects.select_related("artist")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        paints = self.object.paints.filter(
            status=Paint.STATUS_ACTIVE
        ).select_related("collection").order_by("year", "title")
        return self.get_mixin_context(
            context,
            paints=paints,
            title=f"Коллекция: {self.object.name}",
        )


class CollectionStatisticsView(DataMixin, TemplateView):
    template_name = "collections/statistics.html"
    title_page = "Статистика арт-галереи"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        collection_stats = Collection.objects.annotate(
            paints_count=Count(
                "paints",
                filter=Q(paints__status=Paint.STATUS_ACTIVE),
            )
        ).order_by("-paints_count", "name")
        artist_stats = Paint.objects.active().values("artist").annotate(
            paints_count=Count("pk"),
            first_year=Min("year"),
            last_year=Max("year"),
        ).order_by("-paints_count", "artist")
        century_stats = Paint.objects.active().values("century").annotate(
            paints_count=Count("pk")
        ).order_by("century")
        totals = Paint.objects.active().aggregate(
            total=Count("pk"),
            average_year=Avg("year"),
            first_year=Min("year"),
            last_year=Max("year"),
        )
        return self.get_mixin_context(
            context,
            collection_stats=collection_stats,
            artist_stats=artist_stats,
            century_stats=century_stats,
            total_paints=totals["total"],
            average_year=totals["average_year"],
            first_year=totals["first_year"],
            last_year=totals["last_year"],
        )


class CollectionCreateView(LoginRequiredMixin, CreateView):
    model = Collection
    form_class = CollectionForm
    template_name = "collections/collection_form.html"
    success_url = reverse_lazy("collections:list")

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)
        if not can_manage_all(request.user) and not user_artist(
            request.user
        ):
            return redirect("users:profile")
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        if not can_manage_all(self.request.user):
            form.instance.artist = user_artist(self.request.user)
        messages.success(self.request, "Коллекция создана.")
        return super().form_valid(form)


class CollectionUpdateView(LoginRequiredMixin, UpdateView):
    model = Collection
    form_class = CollectionForm
    template_name = "collections/collection_form.html"
    pk_url_kwarg = "collection_id"
    success_url = reverse_lazy("collections:list")

    def get_queryset(self):
        queryset = Collection.objects.select_related("artist")
        if can_manage_all(self.request.user):
            return queryset
        return queryset.filter(artist__user=self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Коллекция обновлена.")
        return super().form_valid(form)


@login_required
@require_POST
def collection_delete(request, collection_id):
    queryset = Collection.objects.all()
    if not can_manage_all(request.user):
        queryset = queryset.filter(artist__user=request.user)
    collection = get_object_or_404(queryset, pk=collection_id)
    if collection.paints.exists():
        messages.error(
            request,
            "Нельзя удалить коллекцию, пока в ней есть произведения.",
        )
    else:
        collection.delete()
        messages.success(request, "Коллекция удалена.")
    return redirect("collections:list")
