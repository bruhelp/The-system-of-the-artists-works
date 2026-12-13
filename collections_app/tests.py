from django.contrib import admin
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from artists_app.models import Artist
from paints.models import Paint
from .admin import CollectionAdmin, PaintInline
from .models import Collection


class CollectionPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.artist = Artist.objects.create(name="Тестовый художник")
        cls.collection = Collection.objects.create(
            name="Тестовая коллекция",
            description="Описание коллекции",
            artist=cls.artist,
        )
        Paint.objects.create(
            title="Тестовая картина",
            artist="Тестовый художник",
            year=1900,
            collection=cls.collection,
        )
        Collection.objects.create(
            name="Пустая коллекция", artist=cls.artist
        )

    def test_collections_list_page(self):
        response = self.client.get("/collections/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Тестовая коллекция")
        self.assertContains(response, "1")
        self.assertContains(response, "Пустая коллекция")

    def test_collection_detail_page(self):
        response = self.client.get(
            f"/collections/{self.collection.pk}/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Тестовая картина")

    def test_unknown_collection_returns_404(self):
        response = self.client.get("/collections/999/")
        self.assertEqual(response.status_code, 404)

    def test_empty_collection_is_displayed(self):
        empty_collection = Collection.objects.get(name="Пустая коллекция")
        response = self.client.get(
            f"/collections/{empty_collection.pk}/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "В этой коллекции пока нет работ.")

    def test_collection_cannot_be_deleted_with_paints(self):
        with self.assertRaises(ProtectedError):
            self.collection.delete()

    def test_collection_shows_public_artist_profile(self):
        response = self.client.get(
            f"/collections/{self.collection.pk}/"
        )
        self.assertContains(response, "Тестовый художник")
        self.assertContains(response, self.artist.get_absolute_url())

    def test_collection_admin_has_paint_inline(self):
        model_admin = admin.site._registry[Collection]
        self.assertIsInstance(model_admin, CollectionAdmin)
        self.assertIn(PaintInline, model_admin.inlines)

    def test_artist_has_related_collections(self):
        self.assertIn(self.collection, self.artist.collections.all())
