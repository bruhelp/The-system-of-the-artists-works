from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from artists_app.models import Artist
from .models import Collection


User = get_user_model()


class CollectionOwnershipTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner", password="StrongPassword123!"
        )
        self.other = User.objects.create_user(
            username="other", password="StrongPassword123!"
        )
        self.artist = Artist.objects.create(
            name="Владелец", user=self.owner
        )
        self.other_artist = Artist.objects.create(
            name="Другой художник", user=self.other
        )
        self.collection = Collection.objects.create(
            name="Моя коллекция", artist=self.artist
        )

    def test_user_can_create_collection_for_own_artist_profile(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("collections:create"),
            {"name": "Новая коллекция", "description": "Описание"},
        )
        self.assertRedirects(response, reverse("collections:list"))
        self.assertTrue(
            Collection.objects.filter(
                name="Новая коллекция",
                artist=self.artist,
            ).exists()
        )

    def test_user_cannot_edit_or_delete_another_users_collection(self):
        self.client.force_login(self.other)
        edit_response = self.client.get(
            reverse(
                "collections:update",
                kwargs={"collection_id": self.collection.pk},
            )
        )
        delete_response = self.client.post(
            reverse(
                "collections:delete",
                kwargs={"collection_id": self.collection.pk},
            )
        )
        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)
        self.assertTrue(
            Collection.objects.filter(pk=self.collection.pk).exists()
        )

    def test_anonymous_user_is_redirected_from_collection_creation(self):
        response = self.client.get(reverse("collections:create"))
        self.assertRedirects(
            response,
            f"{reverse('users:login')}?next={reverse('collections:create')}",
        )
