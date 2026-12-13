from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Управление арт-галереей"
admin.site.site_title = "Арт-галерея"
admin.site.index_title = "Каталог произведений и коллекций"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("users/", include("users.urls")),
    path("", include("homepage.urls")),
    path("paints/", include("paints.urls")),
    path("artists/", include("artists_app.urls")),
    path("collections/", include("collections_app.urls")),
]

if settings.DEBUG:
    import debug_toolbar

    urlpatterns += [
        path("__debug__/", include(debug_toolbar.urls)),
    ]

handler404 = "homepage.views.page_not_found"

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
