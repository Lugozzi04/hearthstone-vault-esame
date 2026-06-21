from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include(("home.urls", "home"), namespace="home")),
    path("cards/", include(("cards.urls", "cards"), namespace="cards")),
    path("decks/", include(("decks.urls", "decks"), namespace="decks")),
    path("meta/", include(("meta.urls", "meta"), namespace="meta")),
    path("tornei/", include(("tournaments.urls", "tournaments"), namespace="tournaments")),
    path("profilo/", include(("profiles.urls", "profiles"), namespace="profiles")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
