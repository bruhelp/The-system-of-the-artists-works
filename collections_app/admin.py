from django.contrib import admin
from django.db.models import Count, Q

from paints.models import Paint
from .models import Collection


class PaintInline(admin.TabularInline):
    """Показывать произведения внутри карточки коллекции."""
    model = Paint
    fields = (
        "title",
        "artist",
        "year",
        "uploaded_image",
        "century",
        "slug",
    )
    readonly_fields = ("century", "slug")
    extra = 0
    show_change_link = True


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "artist", "paints_count")
    list_display_links = ("name",)
    search_fields = ("name", "description", "artist__name")
    ordering = ("name",)
    list_per_page = 25
    readonly_fields = ("id",)
    list_select_related = ("artist",)
    inlines = (PaintInline,)

    @admin.display(description="Количество работ", ordering="paints_count")
    def paints_count(self, obj):
        return obj.paints_count

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.annotate(
            paints_count=Count(
                "paints",
                filter=Q(paints__status=Paint.STATUS_ACTIVE),
            )
        )
