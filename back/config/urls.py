from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from config.views import robots_txt, seo_meta, sitemap_xml, spa_index

urlpatterns = [
    path("api/seo/", seo_meta),
    path("sitemap.xml", sitemap_xml),
    path("robots.txt", robots_txt),
    path("api/", include("api.urls")),
]

if settings.ENABLE_DJANGO_ADMIN:
    urlpatterns.insert(0, path("dashboard-ctrl-panel/", admin.site.urls))

# django.conf.urls.static.static() returns [] when DEBUG is off, so media
# would disappear in production; serve it explicitly behind SERVE_MEDIA.
if settings.DEBUG or settings.SERVE_MEDIA:
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    ]

# Single Docker container: every other path is a route of the Vue site -> index.html.
# Must stay last. /assets/ is excluded so a missing build file is a real 404.
urlpatterns += [
    re_path(r"^(?!(?:api|media|static|assets|dashboard-ctrl-panel)/).*$", spa_index),
]
