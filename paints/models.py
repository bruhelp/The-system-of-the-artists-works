"""Модели произведений искусства."""
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q, Value
from django.db.models.functions import Cast
from django.urls import reverse
from django.utils.text import slugify
from unidecode import unidecode

from collections_app.models import Collection
from .validators import validate_image_size


class PaintQuerySet(models.QuerySet):
    """Запросы каталога произведений."""

    def active(self):
        """Вернуть работы, которые находятся в учёте."""
        return self.filter(status=Paint.STATUS_ACTIVE)

    def archived(self):
        """Вернуть снятые с учёта работы."""
        return self.filter(status=Paint.STATUS_ARCHIVED)

    def search(self, query):
        """Искать произведения по названию или автору."""
        if not query:
            return self
        return self.filter(
            Q(title__icontains=query) | Q(artist__icontains=query)
        )

    def for_year_range(self, first_year=None, last_year=None):
        """Ограничить произведения указанным диапазоном лет."""
        queryset = self
        if first_year is not None:
            queryset = queryset.filter(year__gte=first_year)
        if last_year is not None:
            queryset = queryset.filter(year__lte=last_year)
        return queryset


class Paint(models.Model):
    STATUS_ACTIVE = "active"
    STATUS_ARCHIVED = "archived"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "В учёте"),
        (STATUS_ARCHIVED, "Снято с учёта"),
    ]

    title = models.CharField(max_length=255, verbose_name="Название")
    artist = models.CharField(max_length=200, verbose_name="Автор")
    size = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="Размер",
    )
    year = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Год создания",
    )
    century = models.GeneratedField(
        expression=Cast(
            (F("year") + Value(99)) / Value(100),
            output_field=models.PositiveSmallIntegerField(),
        ),
        output_field=models.PositiveSmallIntegerField(),
        db_persist=False,
        verbose_name="Век создания",
    )
    slug = models.SlugField(
        max_length=220,
        unique=True,
        editable=False,
        verbose_name="URL-идентификатор",
    )
    image = models.CharField(
        max_length=500,
        blank=True,
        default="",
        verbose_name="Изображение",
    )
    uploaded_image = models.ImageField(
        upload_to="paints/",
        blank=True,
        validators=[validate_image_size],
        verbose_name="Загруженное изображение",
    )
    technic = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="Техника",
    )
    material = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="Материал",
    )
    collection = models.ForeignKey(
        Collection,
        on_delete=models.PROTECT,
        related_name="paints",
        db_column="collection_id",
        db_index=False,
        verbose_name="Коллекция",
    )
    status = models.CharField(
        max_length=16,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
        db_index=True,
        verbose_name="Статус учёта",
    )

    objects = PaintQuerySet.as_manager()

    class Meta:
        db_table = "paints"
        ordering = ["year", "title"]
        verbose_name = "Произведение"
        verbose_name_plural = "Произведения"
        permissions = [
            ("manage_all_paints", "Может управлять всеми произведениями"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(year__gte=1),
                name="paint_year_positive",
            ),
            models.UniqueConstraint(
                fields=["title", "artist", "year", "collection"],
                condition=Q(status="active"),
                name="paint_active_duplicate",
            ),
        ]
        indexes = [
            models.Index(fields=["year"], name="paint_year_idx"),
            models.Index(fields=["artist"], name="paint_artist_idx"),
            models.Index(
                fields=["collection"],
                name="paint_collection_idx",
            ),
        ]

    def __str__(self):
        return f"{self.title} ({self.year})"

    def save(self, *args, **kwargs):
        """Создать постоянный URL-идентификатор при первом сохранении."""
        if self.slug:
            return super().save(*args, **kwargs)

        base_slug = slugify(unidecode(self.title)) or "artwork"
        is_new = self._state.adding
        if is_new:
            kwargs.pop("update_fields", None)
            super().save(*args, **kwargs)

        suffix = f"-{self.pk}"
        self.slug = f"{base_slug[:220 - len(suffix)]}{suffix}"
        if is_new:
            return super().save(
                update_fields=["slug"],
                using=self._state.db,
            )

        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = set(update_fields) | {"slug"}
        return super().save(*args, **kwargs)

    def get_absolute_url(self):
        """Вернуть адрес подробной страницы произведения."""
        return reverse("paints:detail", kwargs={"slug": self.slug})
