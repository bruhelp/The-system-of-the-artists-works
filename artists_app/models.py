"""Профили художников арт-галереи."""
from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from unidecode import unidecode


class Artist(models.Model):
    name = models.CharField(
        max_length=200,
        verbose_name="Имя художника",
    )
    biography = models.TextField(
        blank=True,
        default="",
        verbose_name="Биография",
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="artist_profile",
        verbose_name="Учётная запись",
    )
    slug = models.SlugField(
        max_length=220,
        unique=True,
        editable=False,
        verbose_name="URL-идентификатор",
    )

    class Meta:
        db_table = "artists"
        ordering = ["name"]
        verbose_name = "Художник"
        verbose_name_plural = "Художники"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        """Создать постоянный URL-идентификатор профиля."""
        if self.slug:
            return super().save(*args, **kwargs)

        is_new = self._state.adding
        base_slug = slugify(unidecode(self.name)) or "artist"
        if is_new:
            kwargs.pop("update_fields", None)
            super().save(*args, **kwargs)

        suffix = f"-{self.pk}"
        self.slug = f"{base_slug[:220 - len(suffix)]}{suffix}"
        if is_new:
            return super().save(update_fields=["slug"])

        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = set(update_fields) | {"slug"}
        return super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("artists:detail", kwargs={"slug": self.slug})
