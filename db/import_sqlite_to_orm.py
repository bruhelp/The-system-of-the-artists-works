"""Перенос данных из исходной базы в Django ORM."""
import os
import sqlite3
from pathlib import Path

import django
from django.core.management import call_command
from django.db import transaction

BASE_DIR = Path(__file__).resolve().parent.parent
SOURCE_DB = BASE_DIR / "data" / "art_gallery.sqlite"
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "gallery.settings")
django.setup()


def main():
    """Перенести коллекции и произведения с прежними ID."""
    from artists_app.models import Artist
    from collections_app.models import Collection
    from paints.models import Paint

    if not SOURCE_DB.exists():
        raise FileNotFoundError(
            f"Исходная база не найдена: {SOURCE_DB}"
        )

    # Создаём отсутствующие таблицы перед импортом данных.
    call_command("migrate", interactive=False)

    # Открываем исходную базу только для чтения.
    source_uri = (
        f"file:{SOURCE_DB.as_posix()}?mode=ro"
    )
    with sqlite3.connect(source_uri, uri=True) as connection:
        connection.row_factory = sqlite3.Row
        collections = connection.execute(
            "SELECT id, name, description FROM collections ORDER BY id"
        ).fetchall()
        paints = connection.execute(
            """
            SELECT id, title, artist, size, year, image, technic, material,
                   collection_id
            FROM paints
            ORDER BY id
            """
        ).fetchall()

    # Сначала создаём художников и коллекции, затем произведения.
    with transaction.atomic():
        for row in collections:
            source_artist = next(
                (
                    paint["artist"]
                    for paint in paints
                    if paint["collection_id"] == row["id"]
                ),
                "Не указан",
            )
            artist, _ = Artist.objects.get_or_create(name=source_artist)
            Collection.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "name": row["name"],
                    "description": row["description"],
                    "artist": artist,
                },
            )

        for row in paints:
            Paint.objects.update_or_create(
                pk=row["id"],
                defaults={
                    "title": row["title"],
                    "artist": row["artist"],
                    "size": row["size"],
                    "year": row["year"],
                    "image": row["image"],
                    "technic": row["technic"],
                    "material": row["material"],
                    "collection_id": row["collection_id"],
                },
            )

    print("Перенос данных завершён.")
    print(f"Художников: {Artist.objects.count()}")
    print(f"Коллекций: {Collection.objects.count()}")
    print(f"Произведений: {Paint.objects.count()}")


if __name__ == "__main__":
    main()
