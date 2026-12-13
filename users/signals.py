from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def create_gallery_editors_group(sender, **kwargs):
    if sender.name != "collections_app":
        return
    group, _ = Group.objects.get_or_create(name="Редакторы галереи")
    permissions = Permission.objects.filter(
        content_type__app_label__in=("paints", "collections_app"),
        codename__in=(
            "view_paint",
            "add_paint",
            "change_paint",
            "delete_paint",
            "manage_all_paints",
            "view_collection",
            "add_collection",
            "change_collection",
            "delete_collection",
            "manage_all_collections",
        ),
    )
    group.permissions.set(permissions)
