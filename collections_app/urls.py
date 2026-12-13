from django.urls import path

from . import views

app_name = "collections"

urlpatterns = [
    path("", views.CollectionListView.as_view(), name="list"),
    path("create/", views.CollectionCreateView.as_view(), name="create"),
    path(
        "statistics/",
        views.CollectionStatisticsView.as_view(),
        name="statistics",
    ),
    path(
        "<int:collection_id>/edit/",
        views.CollectionUpdateView.as_view(),
        name="update",
    ),
    path(
        "<int:collection_id>/delete/",
        views.collection_delete,
        name="delete",
    ),
    path(
        "<int:collection_id>/",
        views.CollectionDetailView.as_view(),
        name="detail",
    ),
]
