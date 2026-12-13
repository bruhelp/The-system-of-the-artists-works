# Initial migration for paintings.
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("collections_app", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="Paint",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "title",
                    models.CharField(max_length=255, verbose_name="Название"),
                ),
                (
                    "artist",
                    models.CharField(max_length=200, verbose_name="Автор"),
                ),
                (
                    "size",
                    models.CharField(
                        blank=True,
                        default="",
                        max_length=100,
                        verbose_name="Размер",
                    ),
                ),
                (
                    "year",
                    models.PositiveIntegerField(
                        validators=[
                            django.core.validators.MinValueValidator(1),
                        ],
                        verbose_name="Год создания",
                    ),
                ),
                (
                    "image",
                    models.CharField(
                        blank=True,
                        default="",
                        max_length=500,
                        verbose_name="Изображение",
                    ),
                ),
                (
                    "technic",
                    models.CharField(
                        blank=True,
                        default="",
                        max_length=100,
                        verbose_name="Техника",
                    ),
                ),
                (
                    "material",
                    models.CharField(
                        blank=True,
                        default="",
                        max_length=100,
                        verbose_name="Материал",
                    ),
                ),
                (
                    "collection",
                    models.ForeignKey(
                        db_column="collection_id",
                        db_index=False,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="paints",
                        to="collections_app.collection",
                        verbose_name="Коллекция",
                    ),
                ),
            ],
            options={
                "db_table": "paints",
                "ordering": ["year", "title"],
                "verbose_name": "Произведение",
                "verbose_name_plural": "Произведения",
            },
        ),
        migrations.AddConstraint(
            model_name="paint",
            constraint=models.CheckConstraint(
                condition=models.Q(("year__gte", 1)),
                name="paint_year_positive",
            ),
        ),
        migrations.AddIndex(
            model_name="paint",
            index=models.Index(fields=["year"], name="paint_year_idx"),
        ),
        migrations.AddIndex(
            model_name="paint",
            index=models.Index(fields=["artist"], name="paint_artist_idx"),
        ),
        migrations.AddIndex(
            model_name="paint",
            index=models.Index(
                fields=["collection"],
                name="paint_collection_idx",
            ),
        ),
    ]
