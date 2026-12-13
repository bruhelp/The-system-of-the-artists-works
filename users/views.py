from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.views import LoginView, PasswordResetView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from artists_app.models import Artist
from .forms import (
    CustomUserCreationForm,
    GalleryAuthenticationForm,
    UserProfileForm,
)
from .models import User


class RegisterView(CreateView):
    form_class = CustomUserCreationForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("users:register_done")

    def form_valid(self, form):
        response = super().form_valid(form)
        Artist.objects.get_or_create(
            user=self.object,
            defaults={"name": self.object.display_name},
        )
        return response


class RegisterDoneView(TemplateView):
    template_name = "registration/register_done.html"


class GalleryLoginView(LoginView):
    authentication_form = GalleryAuthenticationForm
    template_name = "registration/login.html"


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    template_name = "registration/profile.html"
    success_url = reverse_lazy("users:profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        response = super().form_valid(form)
        Artist.objects.filter(user=self.object).update(
            name=self.object.display_name
        )
        messages.success(self.request, "Профиль обновлён.")
        return response


class GalleryPasswordResetView(PasswordResetView):
    """Отправить письмо сброса через текущий почтовый backend."""

    def form_valid(self, form):
        if (
            settings.EMAIL_BACKEND
            == "django.core.mail.backends.filebased.EmailBackend"
        ):
            Path(settings.EMAIL_FILE_PATH).mkdir(
                parents=True,
                exist_ok=True,
            )
        form.save(
            subject_template_name=self.subject_template_name,
            email_template_name=self.email_template_name,
            use_https=self.request.is_secure(),
            token_generator=self.token_generator,
            from_email=self.from_email,
            request=self.request,
            html_email_template_name=self.html_email_template_name,
            extra_email_context=self.extra_email_context,
        )
        return super(PasswordResetView, self).form_valid(form)
