from django.contrib import admin

from .models import Paint


@admin.register(Paint)
class PaintAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "artist",
        "year",
        "century",
        "collection",
        "status",
    )
    list_display_links = ("title",)
    list_filter = ("status", "century", "year", "collection")
    search_fields = ("title", "artist", "collection__name")
    ordering = ("-year", "title")
    list_per_page = 25
    readonly_fields = ("id", "slug", "century")
    list_select_related = ("collection",)
    view_on_site = True
