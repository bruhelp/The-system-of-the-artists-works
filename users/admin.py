from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Профиль", {"fields": ("display_name",)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Дополнительные данные", {
            "classes": ("wide",),
            "fields": ("display_name", "email"),
        }),
    )
    list_display = (
        "username",
        "display_name",
        "email",
        "is_staff",
        "is_active",
    )
    search_fields = ("username", "display_name", "email")
