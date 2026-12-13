from django.urls import path

from . import views

app_name = "paints"

urlpatterns = [
    path("", views.PaintListView.as_view(), name="list"),
    path("search/", views.paint_search, name="search"),
    path("create/", views.PaintCreateView.as_view(), name="create"),
    path(
        "<int:paint_id>/edit/",
        views.PaintUpdateView.as_view(),
        name="update",
    ),
    path(
        "<int:paint_id>/archive/",
        views.paint_archive,
        name="archive",
    ),
    path("<int:paint_id>/delete/", views.paint_delete, name="delete"),
    path("<int:paint_id>/", views.paint_detail_by_id, name="legacy_detail"),
    path("<slug:slug>/", views.PaintDetailView.as_view(), name="detail"),
]
