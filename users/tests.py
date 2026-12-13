import shutil
import tempfile
from pathlib import Path

from django.core import mail
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse

from artists_app.models import Artist
from .forms import CustomUserCreationForm, UserProfileForm


User = get_user_model()


class UserAccountTests(TestCase):
    def test_account_forms_enforce_user_field_lengths(self):
        long_display_name = "А" * 151
        long_email = f"{'a' * 244}@example.com"

        profile_form = UserProfileForm(
            {
                "display_name": long_display_name,
                "email": "artist@example.com",
            }
        )
        profile_email_form = UserProfileForm(
            {
                "display_name": "Художник",
                "email": long_email,
            }
        )
        registration_form = CustomUserCreationForm(
            {
                "username": "artist",
                "display_name": "Художник",
                "email": long_email,
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            }
        )

        self.assertFalse(profile_form.is_valid())
        self.assertIn("display_name", profile_form.errors)
        self.assertFalse(profile_email_form.is_valid())
        self.assertIn("email", profile_email_form.errors)
        self.assertFalse(registration_form.is_valid())
        self.assertIn("email", registration_form.errors)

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
        done_page = self.client.get(reverse("users:password_reset_done"))
        self.assertContains(done_page, "Проверьте почту")
        self.assertTrue(list(Path(email_dir).glob("*.log")))

    def test_password_reset_creates_directory_without_matching_account(self):
        email_dir = Path(tempfile.mkdtemp()) / "sent_emails"
        self.addCleanup(
            shutil.rmtree,
            email_dir.parent,
            ignore_errors=True,
        )

        with override_settings(
            EMAIL_BACKEND="django.core.mail.backends.filebased.EmailBackend",
            EMAIL_FILE_PATH=email_dir,
        ):
            response = self.client.post(
                reverse("users:password_reset"),
                {"email": "not-registered@example.com"},
            )

        self.assertRedirects(
            response,
            reverse("users:password_reset_done"),
        )
        self.assertTrue(email_dir.is_dir())
        self.assertEqual(list(email_dir.iterdir()), [])

    def test_password_reset_token_changes_password(self):
        user = User.objects.create_user(
            username="token-reset-user",
            password="OriginalPassword123!",
            email="token-reset@example.com",
        )

        with override_settings(
            EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
        ):
            response = self.client.post(
                reverse("users:password_reset"),
                {"email": user.email},
            )

        self.assertRedirects(
            response,
            reverse("users:password_reset_done"),
        )
        reset_link = next(
            part
            for part in mail.outbox[0].body.split()
            if "/users/reset/" in part
        )
        response = self.client.get(reset_link)
        self.assertEqual(response.status_code, 302)

        response = self.client.get(response.url)
        self.assertEqual(response.status_code, 200)
        response = self.client.post(
            response.request["PATH_INFO"],
            {
                "new_password1": "NewStrongPassword456!",
                "new_password2": "NewStrongPassword456!",
            },
        )

        self.assertRedirects(
            response,
            reverse("users:password_reset_complete"),
        )
        user.refresh_from_db()
        self.assertTrue(user.check_password("NewStrongPassword456!"))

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
