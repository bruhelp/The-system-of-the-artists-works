from django.contrib import admin
from django.db.models import Count

from .models import Artist


@admin.register(Artist)
class ArtistAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "user", "collections_count")
    list_display_links = ("name",)
    search_fields = ("name", "biography", "user__username")
    ordering = ("name",)
    readonly_fields = ("id", "slug")

    @admin.display(
        description="Количество коллекций",
        ordering="collections_count",
    )
    def collections_count(self, obj):
        return obj.collections_count

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            collections_count=Count("collections")
        )
