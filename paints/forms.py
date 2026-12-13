"""Формы каталога и произведений искусства."""
from django import forms
from django.core.exceptions import ValidationError

from collections_app.models import Collection
from .models import Paint
from .validators import validate_image_size


SORT_CHOICES = [
    ("year", "Сначала ранние"),
    ("year_desc", "Сначала поздние"),
    ("title", "По названию"),
    ("artist", "По автору"),
    ("collection", "По коллекции"),
]


class PaintFilterForm(forms.Form):
    """Проверить параметры поиска и фильтрации каталога."""
    q = forms.CharField(
        required=False,
        max_length=255,
        label="Название или автор",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Введите название или имя автора",
            }
        ),
    )
    collection = forms.ChoiceField(
        required=False,
        label="Коллекция",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    min_year = forms.IntegerField(
        required=False,
        min_value=1,
        label="Год от",
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": 1}
        ),
    )
    max_year = forms.IntegerField(
        required=False,
        min_value=1,
        label="Год до",
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": 1}
        ),
    )
    sort = forms.ChoiceField(
        required=False,
        choices=SORT_CHOICES,
        initial="year",
        label="Сортировка",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        collection_names = Collection.objects.order_by("name").values_list(
            "name", "name"
        ).distinct()
        self.fields["collection"].choices = [
            ("", "Все коллекции"),
            *collection_names,
        ]

    def clean_q(self):
        return self.cleaned_data["q"].strip()

    def clean(self):
        cleaned_data = super().clean()
        min_year = cleaned_data.get("min_year")
        max_year = cleaned_data.get("max_year")
        if (
            min_year is not None
            and max_year is not None
            and min_year > max_year
        ):
            raise ValidationError(
                "Начальный год не может быть больше конечного."
            )
        return cleaned_data


class PaintYearSearchForm(forms.Form):
    """Проверить диапазон лет для отдельной страницы поиска."""
    min_year = forms.IntegerField(
        min_value=1,
        label="С года",
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": 1}
        ),
    )
    max_year = forms.IntegerField(
        min_value=1,
        label="По год",
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": 1}
        ),
    )

    def clean(self):
        cleaned_data = super().clean()
        min_year = cleaned_data.get("min_year")
        max_year = cleaned_data.get("max_year")
        if (
            min_year is not None
            and max_year is not None
            and min_year > max_year
        ):
            raise ValidationError(
                "Начальный год не может быть больше конечного."
            )
        return cleaned_data


class PaintForm(forms.ModelForm):
    """Создать или изменить произведение искусства."""
    image = forms.URLField(
        required=False,
        max_length=500,
        label="Ссылка на изображение",
        help_text="Необязательная внешняя ссылка на изображение.",
        widget=forms.URLInput(attrs={"class": "form-control"}),
    )
    uploaded_image = forms.ImageField(
        required=False,
        label="Загрузить изображение",
        help_text="Допустимые изображения до 5 МБ.",
        validators=[validate_image_size],
        widget=forms.ClearableFileInput(
            attrs={
                "class": "form-control",
                "accept": "image/jpeg,image/png,image/webp",
            }
        ),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None and not (
            user.is_superuser or user.has_perm("paints.manage_all_paints")
        ):
            self.fields["collection"].queryset = Collection.objects.filter(
                artist__user=user
            )

    class Meta:
        model = Paint
        fields = [
            "title",
            "artist",
            "year",
            "size",
            "technic",
            "material",
            "collection",
            "image",
            "uploaded_image",
        ]
        labels = {
            "title": "Название произведения",
            "artist": "Художник",
            "year": "Год создания",
            "size": "Размер",
            "technic": "Техника",
            "material": "Материал",
            "collection": "Коллекция",
            "image": "Ссылка на изображение",
        }
        help_texts = {
            "image": "Необязательная внешняя ссылка на изображение.",
            "collection": "Выберите коллекцию, в которую входит работа.",
        }
        widgets = {
            "title": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Название"}
            ),
            "artist": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Автор"}
            ),
            "year": forms.NumberInput(
                attrs={"class": "form-control", "min": 1}
            ),
            "size": forms.TextInput(attrs={"class": "form-control"}),
            "technic": forms.TextInput(attrs={"class": "form-control"}),
            "material": forms.TextInput(attrs={"class": "form-control"}),
            "collection": forms.Select(attrs={"class": "form-select"}),
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise ValidationError("Укажите название произведения.")
        return title

    def clean_artist(self):
        artist = self.cleaned_data["artist"].strip()
        if not artist:
            raise ValidationError("Укажите имя художника.")
        return artist
