import shutil
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse

from artists_app.models import Artist


User = get_user_model()


class UserAccountTests(TestCase):
    def test_registration_creates_user_artist_and_done_page(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "username": "new_artist",
                "display_name": "Новый художник",
                "email": "artist@example.com",
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
        )
        user = User.objects.get(username="new_artist")
        self.assertRedirects(response, reverse("users:register_done"))
        self.assertTrue(Artist.objects.filter(user=user).exists())
        self.assertEqual(
            self.client.get(reverse("users:register_done")).status_code,
            200,
        )

    def test_login_and_logout(self):
        User.objects.create_user(
            username="member",
            password="StrongPassword123!",
        )
        response = self.client.post(
            reverse("users:login"),
            {"username": "member", "password": "StrongPassword123!"},
        )
        self.assertRedirects(response, reverse("homepage:index"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        response = self.client.post(reverse("users:logout"))
        self.assertRedirects(response, reverse("homepage:index"))

    def test_profile_is_private_and_username_is_not_editable(self):
        user = User.objects.create_user(
            username="profile-user",
            password="StrongPassword123!",
            display_name="Исходное имя",
            email="old@example.com",
        )
        response = self.client.get(reverse("users:profile"))
        self.assertRedirects(
            response,
            f"{reverse('users:login')}?next={reverse('users:profile')}",
        )
        self.client.force_login(user)
        response = self.client.post(
            reverse("users:profile"),
            {
                "username": "changed",
                "display_name": "Новое имя",
                "email": "new@example.com",
            },
        )
        user.refresh_from_db()
        self.assertRedirects(response, reverse("users:profile"))
        self.assertEqual(user.username, "profile-user")
        self.assertEqual(user.display_name, "Новое имя")
        self.assertEqual(user.email, "new@example.com")

    def test_password_reset_email_is_written_to_file_backend(self):
        email_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, email_dir, ignore_errors=True)

        User.objects.create_user(
            username="reset-user",
            password="StrongPassword123!",
            email="reset@example.com",
        )

        with override_settings(
            EMAIL_BACKEND="django.core.mail.backends.filebased.EmailBackend",
            EMAIL_FILE_PATH=email_dir,
        ):
            response = self.client.post(
                reverse("users:password_reset"),
                {"email": "reset@example.com"},
            )

        self.assertRedirects(
            response,
            reverse("users:password_reset_done"),
        )
        self.assertTrue(list(Path(email_dir).glob("*.log")))

    def test_gallery_editors_group_has_management_permissions(self):
        group = Group.objects.get(name="Редакторы галереи")
        codenames = set(
            group.permissions.values_list("codename", flat=True)
        )
        self.assertIn("manage_all_paints", codenames)
        self.assertIn("manage_all_collections", codenames)

    def test_navigation_changes_for_authenticated_user(self):
        user = User.objects.create_user(
            username="nav-user",
            password="StrongPassword123!",
        )
        anonymous = self.client.get("/")
        self.assertContains(anonymous, "Регистрация")
        self.client.force_login(user)
        authenticated = self.client.get("/")
        self.assertContains(authenticated, 'class="profile-avatar"')
        self.assertNotContains(authenticated, "Сменить пароль")
        self.assertNotContains(authenticated, "Выйти")

    def test_account_page_contains_profile_password_and_logout_actions(self):
        user = User.objects.create_user(
            username="account-user",
            password="StrongPassword123!",
        )
        self.client.force_login(user)
        response = self.client.get(reverse("users:profile"))
        self.assertContains(response, "Сохранить изменения")
        self.assertContains(response, reverse("users:password_change"))
        self.assertContains(response, reverse("users:logout"))
