from django.urls import path

from .views import (
    DeckCreateView,
    DeckDetailView,
    DeckGalleryView,
    MyDecksView,
    add_deck_comment,
    deck_delete,
    toggle_deck_like,
)

app_name = "decks"

urlpatterns = [
    path("", DeckGalleryView.as_view(), name="deck_gallery"),
    path("mine/", MyDecksView.as_view(), name="my_decks"),
    path("new/", DeckCreateView.as_view(), name="deck_create"),
    path("<int:pk>/", DeckDetailView.as_view(), name="deck_detail"),
    path("<int:pk>/delete/", deck_delete, name="deck_delete"),
    path("<int:pk>/comments/", add_deck_comment, name="deck_comment"),
    path("<int:pk>/likes/", toggle_deck_like, name="deck_like"),
]
