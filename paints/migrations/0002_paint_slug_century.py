from django.db import migrations, models
from django.db.models import F, Value
from django.db.models.functions import Cast
from django.utils.text import slugify
from unidecode import unidecode


def populate_paint_slugs(apps, schema_editor):
    Paint = apps.get_model("paints", "Paint")
    for paint in Paint.objects.order_by("pk").iterator():
        base_slug = slugify(unidecode(paint.title)) or "artwork"
        suffix = f"-{paint.pk}"
        paint.slug = f"{base_slug[:220 - len(suffix)]}{suffix}"
        paint.save(update_fields=["slug"])


class Migration(migrations.Migration):
    dependencies = [
        ("paints", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="paint",
            name="slug",
            field=models.SlugField(
                blank=True,
                editable=False,
                max_length=220,
                verbose_name="URL-идентификатор",
            ),
        ),
        migrations.AddField(
            model_name="paint",
            name="century",
            field=models.GeneratedField(
                db_persist=False,
                expression=Cast(
                    (F("year") + Value(99)) / Value(100),
                    output_field=models.PositiveSmallIntegerField(),
                ),
                output_field=models.PositiveSmallIntegerField(),
                verbose_name="Век создания",
            ),
        ),
        migrations.RunPython(
            populate_paint_slugs,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="paint",
            name="slug",
            field=models.SlugField(
                editable=False,
                max_length=220,
                unique=True,
                verbose_name="URL-идентификатор",
            ),
        ),
    ]
