from django.urls import path

from . import views

app_name = "artists"

urlpatterns = [
    path("", views.ArtistListView.as_view(), name="list"),
    path("<slug:slug>/", views.ArtistDetailView.as_view(), name="detail"),
]
