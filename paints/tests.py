import shutil
import tempfile
from io import BytesIO
from pathlib import Path

from PIL import Image

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings

from artists_app.models import Artist
from collections_app.models import Collection
from .admin import PaintAdmin
from .forms import PaintFilterForm
from homepage.views import HomePageView
from .models import Paint
from .views import (
    PaintCreateView,
    PaintDetailView,
    PaintListView,
    PaintUpdateView,
)


def make_test_image():
    """Создать небольшое PNG-изображение для проверки загрузки."""
    image_buffer = BytesIO()
    Image.new("RGB", (1, 1), color="white").save(
        image_buffer,
        format="PNG",
    )
    return image_buffer.getvalue()


class GalleryPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.artist = Artist.objects.create(
            name="Михаил Александрович Врубель"
        )
        cls.collection = Collection.objects.create(
            name="Шедевры Государственной Третьяковской галереи",
            description="Коллекция русской живописи",
            artist=cls.artist,
        )
        Paint.objects.create(
            title="Демон сидящий",
            artist="Михаил Александрович Врубель",
            size="116.5 на 213.8",
            year=1890,
            image="https://example.com/demon.webp",
            technic="Масло",
            material="Холст",
            collection=cls.collection,
        )
        Paint.objects.create(
            title="Царевна-Лебедь",
            artist="Михаил Александрович Врубель",
            size="142.5 на 93.5",
            year=1900,
            image="https://example.com/swan.webp",
            technic="Масло",
            material="Холст",
            collection=cls.collection,
        )

    def test_paint_admin_is_registered(self):
        self.assertIsInstance(admin.site._registry[Paint], PaintAdmin)

    def test_homepage(self):
        response = self.client.get("/")
        self.assertIs(
            response.resolver_match.func.view_class, HomePageView
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["title"],
            "Система учёта работ художника",
        )
        self.assertContains(response, "Система учёта работ художника")
        self.assertEqual(response.context["site_name"], "Арт-галерея")
        self.assertEqual(response.context["gallery_paints_count"], 2)
        self.assertEqual(response.context["gallery_collections_count"], 1)

    def test_paints_list_page(self):
        response = self.client.get("/paints/")
        self.assertIs(
            response.resolver_match.func.view_class, PaintListView
        )
        self.assertEqual(response.context["title"], "Каталог произведений")
        self.assertTrue(response.context["page_description"])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Демон сидящий")
        self.assertContains(response, "Царевна-Лебедь")
        self.assertNotContains(response, "Добавить произведение")

    def test_paint_detail_page_uses_related_collection(self):
        paint = Paint.objects.get(title="Демон сидящий")
        response = self.client.get(paint.get_absolute_url())
        self.assertIs(
            response.resolver_match.func.view_class, PaintDetailView
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Михаил Александрович Врубель")
        self.assertContains(response, "19")
        self.assertContains(response, "Масло")
        self.assertContains(response, self.collection.name)

    def test_archiving_hides_paint_and_allows_adding_it_again(self):
        user = get_user_model().objects.create_user(
            username="archive-owner",
            password="StrongPassword123!",
        )
        self.artist.user = user
        self.artist.save()
        self.client.force_login(user)
        paint = Paint.objects.get(title="Демон сидящий")

        confirm = self.client.get(f"/paints/{paint.pk}/archive/")
        self.assertEqual(confirm.status_code, 200)
        response = self.client.post(f"/paints/{paint.pk}/archive/")
        self.assertRedirects(response, "/paints/")

        paint.refresh_from_db()
        self.assertEqual(paint.status, Paint.STATUS_ARCHIVED)
        self.assertEqual(
            self.client.get(paint.get_absolute_url()).status_code,
            404,
        )
        catalog = self.client.get("/paints/", {"q": paint.title})
        self.assertNotIn(
            paint.pk,
            [listed_paint.pk for listed_paint in catalog.context["paints"]],
        )
        self.assertEqual(
            self.client.get("/").context["gallery_paints_count"],
            1,
        )
        collection_page = self.client.get(
            f"/collections/{self.collection.pk}/"
        )
        self.assertNotContains(collection_page, paint.title)
        statistics = self.client.get("/collections/statistics/")
        self.assertContains(statistics, "Всего произведений в каталоге: 1")
        create_response = self.client.post(
            "/paints/create/",
            {
                "title": paint.title,
                "artist": paint.artist,
                "year": str(paint.year),
                "collection": str(paint.collection_id),
                "image": "",
            },
        )
        self.assertEqual(create_response.status_code, 302)
        active_copy = Paint.objects.get(
            title=paint.title,
            status=Paint.STATUS_ACTIVE,
        )
        self.assertEqual(active_copy.status, Paint.STATUS_ACTIVE)

    def test_other_user_cannot_archive_paint(self):
        other_user = get_user_model().objects.create_user(
            username="archive-other",
            password="StrongPassword123!",
        )
        Artist.objects.create(name="Другой владелец", user=other_user)
        self.client.force_login(other_user)
        paint = Paint.objects.get(title="Демон сидящий")

        response = self.client.post(f"/paints/{paint.pk}/archive/")

        self.assertEqual(response.status_code, 404)
        paint.refresh_from_db()
        self.assertEqual(paint.status, Paint.STATUS_ACTIVE)

    def test_gallery_editor_can_update_another_users_paint(self):
        editor = get_user_model().objects.create_user(
            username="gallery-editor",
            password="StrongPassword123!",
        )
        editor.groups.add(Group.objects.get(name="Редакторы галереи"))
        self.client.force_login(editor)
        paint = Paint.objects.get(title="Демон сидящий")

        response = self.client.post(
            f"/paints/{paint.pk}/edit/",
            {
                "title": "Изменено редактором",
                "artist": paint.artist,
                "year": str(paint.year),
                "collection": str(self.collection.pk),
                "size": paint.size,
                "technic": paint.technic,
                "material": paint.material,
                "image": paint.image,
            },
        )

        self.assertEqual(response.status_code, 302)
        paint.refresh_from_db()
        self.assertEqual(paint.title, "Изменено редактором")

    def test_user_cannot_create_paint_in_another_users_collection(self):
        user = get_user_model().objects.create_user(
            username="foreign-collection-user",
            password="StrongPassword123!",
        )
        Artist.objects.create(name="Свой профиль", user=user)
        self.client.force_login(user)
        paint_count = Paint.objects.count()

        response = self.client.post(
            "/paints/create/",
            {
                "title": "Чужая коллекция",
                "artist": "Художник",
                "year": "2022",
                "collection": str(self.collection.pk),
                "image": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].has_error("collection"))
        self.assertEqual(Paint.objects.count(), paint_count)

    def test_unknown_paint_returns_404(self):
        response = self.client.get("/paints/999/")
        self.assertEqual(response.status_code, 404)

    def test_old_numeric_url_redirects_to_slug(self):
        paint = Paint.objects.get(title="Демон сидящий")
        response = self.client.get(f"/paints/{paint.pk}/")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response.url, paint.get_absolute_url())

    def test_slug_is_generated_and_absolute_url_is_valid(self):
        paint = Paint.objects.get(title="Демон сидящий")
        self.assertTrue(paint.slug.startswith("demon-sidiashchii-"))
        self.assertEqual(
            paint.get_absolute_url(),
            f"/paints/{paint.slug}/",
        )

    def test_century_is_calculated_by_database(self):
        paint = Paint.objects.get(title="Демон сидящий")
        self.assertEqual(paint.century, 19)
        paint.year = 1920
        paint.save()
        paint.refresh_from_db()
        self.assertEqual(paint.century, 20)

    def test_custom_queryset_methods(self):
        results = Paint.objects.search("Врубель").for_year_range(1890, 1895)
        self.assertEqual(results.count(), 1)
        self.assertEqual(results.first().title, "Демон сидящий")

    def test_paint_search(self):
        response = self.client.get(
            "/paints/search/",
            {"min_year": "1890", "max_year": "1895"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Демон сидящий")
        self.assertNotContains(response, "Царевна-Лебедь")

    def test_paint_search_rejects_invalid_range(self):
        response = self.client.get(
            "/paints/search/",
            {"min_year": "1900", "max_year": "1890"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Начальный год")

    def test_catalog_searches_by_title_and_artist(self):
        response = self.client.get("/paints/", {"q": "Врубель"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Демон сидящий")
        title_response = self.client.get("/paints/", {"q": "Демон"})
        self.assertContains(title_response, "Демон сидящий")

    def test_catalog_filters_by_collection_and_year(self):
        response = self.client.get(
            "/paints/",
            {
                "collection": self.collection.name,
                "min_year": "1895",
                "max_year": "1905",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Царевна-Лебедь")
        self.assertNotContains(response, "Демон сидящий")

    def test_catalog_form_rejects_invalid_values(self):
        response = self.client.get(
            "/paints/",
            {"min_year": "abc", "sort": "unknown"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Проверьте параметры фильтрации")
        self.assertTrue(response.context["form"].errors)

    def test_filter_form_validates_year_range(self):
        form = PaintFilterForm(
            {"min_year": "2000", "max_year": "1900"}
        )
        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)

    def test_catalog_pagination_and_query_parameters(self):
        for number in range(3, 10):
            Paint.objects.create(
                title=f"Работа {number}",
                artist="Тестовый художник",
                year=1900 + number,
                collection=self.collection,
            )
        response = self.client.get(
            "/paints/",
            {"q": "Работа", "sort": "title", "page": "2"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(response.context["query"], "Работа")
        self.assertContains(response, "q=")
        self.assertContains(response, "sort=title")

    def test_invalid_page_number_returns_first_page(self):
        response = self.client.get("/paints/", {"page": "abc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 1)

    def test_statistics_page(self):
        response = self.client.get("/collections/statistics/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Всего произведений в каталоге: 2")
        self.assertContains(response, "Михаил Александрович Врубель")
        self.assertContains(response, "19 век")

    def test_orm_create_update_delete(self):
        paint = Paint.objects.create(
            title="Тестовая работа",
            artist="Тестовый автор",
            year=2000,
            collection=self.collection,
        )
        original_slug = paint.slug
        paint.title = "Обновлённая работа"
        paint.save()
        self.assertEqual(paint.slug, original_slug)
        self.assertTrue(
            Paint.objects.filter(pk=paint.pk, title="Обновлённая работа")
            .exists()
        )
        paint.delete()
        self.assertFalse(Paint.objects.filter(pk=paint.pk).exists())

    def test_create_paint_with_modelform(self):
        user = get_user_model().objects.create_user(
            username="creator", password="StrongPassword123!"
        )
        self.artist.user = user
        self.artist.save()
        self.client.force_login(user)
        get_response = self.client.get("/paints/create/")
        self.assertIs(
            get_response.resolver_match.func.view_class, PaintCreateView
        )
        response = self.client.post(
            "/paints/create/",
            {
                "title": "Новая работа",
                "artist": "Новый художник",
                "year": "2020",
                "collection": str(self.collection.pk),
                "size": "50x60",
                "technic": "Акрил",
                "material": "Холст",
                "image": "",
            },
        )
        paint = Paint.objects.get(title="Новая работа")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, paint.get_absolute_url())

    def test_invalid_paint_is_not_saved(self):
        user = get_user_model().objects.create_user(
            username="creator2", password="StrongPassword123!"
        )
        self.artist.user = user
        self.artist.save()
        self.client.force_login(user)
        response = self.client.post(
            "/paints/create/",
            {
                "title": "",
                "artist": "Автор",
                "year": "0",
                "collection": str(self.collection.pk),
                "image": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Paint.objects.filter(artist="Автор").exists())
        self.assertTrue(response.context["form"].errors)

    def test_update_paint_changes_existing_record(self):
        user = get_user_model().objects.create_user(
            username="editor", password="StrongPassword123!"
        )
        self.artist.user = user
        self.artist.save()
        self.client.force_login(user)
        paint = Paint.objects.get(title="Демон сидящий")
        get_response = self.client.get(f"/paints/{paint.pk}/edit/")
        self.assertIs(
            get_response.resolver_match.func.view_class, PaintUpdateView
        )
        response = self.client.post(
            f"/paints/{paint.pk}/edit/",
            {
                "title": "Демон обновлённый",
                "artist": paint.artist,
                "year": str(paint.year),
                "collection": str(self.collection.pk),
                "size": paint.size,
                "technic": paint.technic,
                "material": paint.material,
                "image": paint.image,
            },
        )
        paint.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(paint.title, "Демон обновлённый")
        self.assertEqual(Paint.objects.count(), 2)

    def test_delete_requires_post_and_confirmation(self):
        user = get_user_model().objects.create_user(
            username="deleter", password="StrongPassword123!"
        )
        self.artist.user = user
        self.artist.save()
        self.client.force_login(user)
        paint = Paint.objects.get(title="Демон сидящий")
        response = self.client.get(f"/paints/{paint.pk}/delete/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Paint.objects.filter(pk=paint.pk).exists())
        response = self.client.post(f"/paints/{paint.pk}/delete/")
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Paint.objects.filter(pk=paint.pk).exists())

    def test_create_form_displays_csrf_token(self):
        user = get_user_model().objects.create_user(
            username="csrf-user", password="StrongPassword123!"
        )
        self.artist.user = user
        self.artist.save()
        self.client.force_login(user)
        response = self.client.get("/paints/create/")
        self.assertContains(response, "csrfmiddlewaretoken")

    def test_create_view_rejects_post_without_csrf_token(self):
        user = get_user_model().objects.create_user(
            username="csrf-check", password="StrongPassword123!"
        )
        self.artist.user = user
        self.artist.save()
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        response = client.post("/paints/create/", {})
        self.assertEqual(response.status_code, 403)

    def test_other_user_cannot_edit_or_delete_paint(self):
        other_user = get_user_model().objects.create_user(
            username="other-owner",
            password="StrongPassword123!",
        )
        Artist.objects.create(name="Другой владелец", user=other_user)
        self.client.force_login(other_user)
        paint = Paint.objects.get(title="Демон сидящий")
        edit_response = self.client.get(
            f"/paints/{paint.pk}/edit/"
        )
        delete_response = self.client.post(
            f"/paints/{paint.pk}/delete/"
        )
        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)
        self.assertTrue(Paint.objects.filter(pk=paint.pk).exists())

    def test_missing_paint_edit_returns_404(self):
        user = get_user_model().objects.create_user(
            username="missing-edit", password="StrongPassword123!"
        )
        self.artist.user = user
        self.artist.save()
        self.client.force_login(user)
        response = self.client.get("/paints/999/edit/")
        self.assertEqual(response.status_code, 404)


class PaintImageUploadTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.media_dir, ignore_errors=True)
        user = get_user_model().objects.create_user(
            username="image-owner", password="StrongPassword123!"
        )
        self.artist = Artist.objects.create(
            name="Тестовый художник", user=user
        )
        self.client.force_login(user)
        self.collection = Collection.objects.create(
            name="Тестовая коллекция", artist=self.artist
        )

    def test_uploaded_image_is_saved_and_displayed(self):
        image = SimpleUploadedFile(
            "artwork.png",
            make_test_image(),
            content_type="image/png",
        )
        response = self.client.post(
            "/paints/create/",
            {
                "title": "Картина с файлом",
                "artist": "Художник",
                "year": "2022",
                "collection": str(self.collection.pk),
                "image": "",
                "uploaded_image": image,
            },
        )
        paint = Paint.objects.get(title="Картина с файлом")
        self.assertEqual(response.status_code, 302)
        image_path = Path(self.media_dir, paint.uploaded_image.name)
        self.assertTrue(image_path.exists())
        detail = self.client.get(paint.get_absolute_url())
        self.assertContains(detail, paint.uploaded_image.url)

    def test_invalid_image_is_not_saved(self):
        image = SimpleUploadedFile(
            "not-image.txt",
            b"not an image",
            content_type="text/plain",
        )
        response = self.client.post(
            "/paints/create/",
            {
                "title": "Неверный файл",
                "artist": "Художник",
                "year": "2022",
                "collection": str(self.collection.pk),
                "image": "",
                "uploaded_image": image,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Paint.objects.filter(title="Неверный файл").exists())
