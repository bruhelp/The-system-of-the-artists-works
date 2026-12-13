"""Классовые представления публичных страниц художников."""
from django.db.models import Count, Prefetch
from django.views.generic import DetailView, ListView

from collections_app.models import Collection
from gallery.utils import DataMixin
from .models import Artist


class ArtistListView(DataMixin, ListView):
    """Показать список художников."""

    model = Artist
    template_name = "artists/artist_list.html"
    context_object_name = "artists"
    title_page = "Художники"

    def get_queryset(self):
        return Artist.objects.annotate(
            collections_count=Count("collections")
        ).order_by("name")


class ArtistDetailView(DataMixin, DetailView):
    """Показать профиль и коллекции художника."""

    model = Artist
    template_name = "artists/artist_detail.html"
    context_object_name = "artist"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        collections = Collection.objects.order_by("name")
        return Artist.objects.prefetch_related(
            Prefetch("collections", queryset=collections)
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            collections=self.object.collections.all(),
            title=f"Художник: {self.object.name}",
        )
