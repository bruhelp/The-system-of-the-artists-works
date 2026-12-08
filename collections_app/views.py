"""Классовые представления коллекций и статистики."""
from django.db.models import Avg, Count, Max, Min
from django.views.generic import DetailView, ListView, TemplateView

from paints.models import Paint
from gallery.utils import DataMixin
from .models import Collection


class CollectionListView(DataMixin, ListView):
    """Показать коллекции и количество работ в каждой из них."""

    model = Collection
    template_name = "collections/collection_list.html"
    context_object_name = "collections"
    title_page = "Галерейные коллекции"

    def get_queryset(self):
        return Collection.objects.select_related("artist").annotate(
            paints_count=Count("paints")
        ).order_by("name")


class CollectionDetailView(DataMixin, DetailView):
    """Показать коллекцию и связанные произведения."""

    model = Collection
    template_name = "collections/collection_detail.html"
    context_object_name = "collection"
    pk_url_kwarg = "collection_id"

    def get_queryset(self):
        return Collection.objects.select_related("artist")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        paints = self.object.paints.order_by("year", "title")
        return self.get_mixin_context(
            context,
            paints=paints,
            title=f"Коллекция: {self.object.name}",
        )


class CollectionStatisticsView(DataMixin, TemplateView):
    """Показать сводные показатели по коллекциям и художникам."""

    template_name = "collections/statistics.html"
    title_page = "Статистика арт-галереи"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        collection_stats = Collection.objects.annotate(
            paints_count=Count("paints")
        ).order_by("-paints_count", "name")

        artist_stats = Paint.objects.values("artist").annotate(
            paints_count=Count("pk"),
            first_year=Min("year"),
            last_year=Max("year"),
        ).order_by("-paints_count", "artist")

        century_stats = Paint.objects.values("century").annotate(
            paints_count=Count("pk")
        ).order_by("century")

        totals = Paint.objects.aggregate(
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
