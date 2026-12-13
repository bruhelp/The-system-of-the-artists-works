from django import forms

from artists_app.models import Artist
from .models import Collection


class CollectionForm(forms.ModelForm):
    class Meta:
        model = Collection
        fields = ("name", "description")
        labels = {
            "name": "Название коллекции",
            "description": "Описание",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and (
            user.is_superuser
            or user.has_perm("collections_app.manage_all_collections")
        ):
            self.fields["artist"] = forms.ModelChoiceField(
                queryset=Artist.objects.order_by("name"),
                label="Художник-владелец",
                widget=forms.Select(attrs={"class": "form-select"}),
            )
