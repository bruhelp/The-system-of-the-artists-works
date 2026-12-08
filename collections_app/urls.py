from django.urls import path

from . import views

app_name = "collections"

urlpatterns = [
    path("", views.CollectionListView.as_view(), name="list"),
    path(
        "statistics/",
        views.CollectionStatisticsView.as_view(),
        name="statistics",
    ),
    path(
        "<int:collection_id>/",
        views.CollectionDetailView.as_view(),
        name="detail",
    ),
]
