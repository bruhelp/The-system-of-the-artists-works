"""Общие данные для шаблонов сайта."""
from artists_app.models import Artist
from collections_app.models import Collection
from paints.models import Paint


def gallery_context(request):
    """Передать название сайта и количество записей в общие шаблоны."""
    return {
        "site_name": "Арт-галерея",
        "gallery_paints_count": Paint.objects.active().count(),
        "gallery_collections_count": Collection.objects.count(),
        "gallery_artists_count": Artist.objects.count(),
    }
