import paints.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("paints", "0002_paint_slug_century"),
    ]

    operations = [
        migrations.AddField(
            model_name="paint",
            name="uploaded_image",
            field=models.ImageField(
                blank=True,
                upload_to="paints/",
                validators=[paints.validators.validate_image_size],
                verbose_name="Загруженное изображение",
            ),
        ),
    ]
