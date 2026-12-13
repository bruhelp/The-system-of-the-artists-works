from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("paints", "0003_paint_uploaded_image"),
    ]
    operations = [
        migrations.AlterModelOptions(
            name="paint",
            options={
                "db_table": "paints",
                "ordering": ["year", "title"],
                "verbose_name": "Произведение",
                "verbose_name_plural": "Произведения",
                "permissions": [
                    (
                        "manage_all_paints",
                        "Может управлять всеми произведениями",
                    ),
                ],
            },
        ),
    ]
