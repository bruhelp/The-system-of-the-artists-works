from django.test import TestCase

from .models import Artist


class ArtistPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.artist = Artist.objects.create(
            name="Иван Айвазовский",
            biography="Русский художник-маринист.",
        )

    def test_artist_list_is_public(self):
        response = self.client.get("/artists/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Иван Айвазовский")

    def test_artist_detail_is_public(self):
        response = self.client.get(self.artist.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, "Русский художник-маринист."
        )

    def test_unknown_artist_returns_404(self):
        response = self.client.get("/artists/unknown-999/")
        self.assertEqual(response.status_code, 404)
