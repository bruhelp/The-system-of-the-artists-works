from django.db import migrations, models
import django.db.models.deletion
from django.utils.text import slugify


def assign_artists_to_collections(apps, schema_editor):
    Artist = apps.get_model("artists_app", "Artist")
    Collection = apps.get_model("collections_app", "Collection")
    Paint = apps.get_model("paints", "Paint")
    database = schema_editor.connection.alias

    for collection in Collection.objects.using(database).all():
        paint = (
            Paint.objects.using(database)
            .filter(collection_id=collection.pk)
            .values("artist")
            .annotate(total=models.Count("pk"))
            .order_by("-total", "artist")
            .first()
        )
        artist_name = paint["artist"] if paint else "Не указан"
        artist, _ = Artist.objects.using(database).get_or_create(
            name=artist_name,
            defaults={
                "slug": f"{slugify(artist_name) or 'artist'}-{collection.pk}",
                "biography": "",
                "user_id": None,
            },
        )
        collection.artist_id = artist.pk
        collection.save(using=database, update_fields=["artist"])


def reverse_assignments(apps, schema_editor):
    Collection = apps.get_model("collections_app", "Collection")
    Collection.objects.using(
        schema_editor.connection.alias
    ).update(artist=None)


class Migration(migrations.Migration):
    dependencies = [
        ("artists_app", "0001_initial"),
        ("collections_app", "0001_initial"),
        ("paints", "0003_paint_uploaded_image"),
    ]
    operations = [
        migrations.AddField(
            model_name="collection",
            name="artist",
            field=models.ForeignKey(
                to="artists_app.artist",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="collections",
                verbose_name="Художник-владелец",
                null=True,
            ),
        ),
        migrations.RunPython(
            assign_artists_to_collections, reverse_assignments
        ),
        migrations.AlterField(
            model_name="collection",
            name="artist",
            field=models.ForeignKey(
                to="artists_app.artist",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="collections",
                verbose_name="Художник-владелец",
            ),
        ),
    ]
