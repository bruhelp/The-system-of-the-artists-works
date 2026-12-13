"""Модели галерейных коллекций."""
from django.db import models

from artists_app.models import Artist


class Collection(models.Model):
    name = models.CharField(max_length=200, verbose_name="Название")
    description = models.TextField(
        blank=True,
        default="",
        verbose_name="Описание",
    )
    artist = models.ForeignKey(
        Artist,
        on_delete=models.PROTECT,
        related_name="collections",
        verbose_name="Художник-владелец",
    )

    class Meta:
        db_table = "collections"
        ordering = ["name"]
        verbose_name = "Коллекция"
        verbose_name_plural = "Коллекции"
        permissions = [
            ("manage_all_collections", "Может управлять всеми коллекциями"),
        ]

    def __str__(self):
        return self.name
