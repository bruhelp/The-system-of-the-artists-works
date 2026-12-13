"""Проверки файлов произведений искусства."""
from django.core.exceptions import ValidationError


MAX_IMAGE_SIZE = 5 * 1024 * 1024


def validate_image_size(image):
    """Ограничить размер изображения пятью мегабайтами."""
    if image.size > MAX_IMAGE_SIZE:
        raise ValidationError(
            "Размер изображения не должен превышать 5 МБ."
        )
