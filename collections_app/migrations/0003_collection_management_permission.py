from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("collections_app", "0002_collection_artist"),
    ]
    operations = [
        migrations.AlterModelOptions(
            name="collection",
            options={
                "db_table": "collections",
                "ordering": ["name"],
                "verbose_name": "Коллекция",
                "verbose_name_plural": "Коллекции",
                "permissions": [
                    (
                        "manage_all_collections",
                        "Может управлять всеми коллекциями",
                    ),
                ],
            },
        ),
    ]
