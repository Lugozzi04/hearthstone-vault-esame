from django.urls import path

from .views import CardDetailView, CardListView

app_name = "cards"

urlpatterns = [
    path("", CardListView.as_view(), name="card_list"),
    path("<str:card_id>/", CardDetailView.as_view(), name="card_detail"),
]
