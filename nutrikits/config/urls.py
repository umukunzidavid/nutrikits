from django.conf import settings
from django.views.static import serve
from django.contrib import admin
from django.urls import include, path, re_path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("kits.urls")),
]

# Uploaded pictures (ads, foods, recipes) are served by Django itself so they also show on a simple host.
# For a busy site, let your web server or object storage serve /media/ instead.
urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT})]
