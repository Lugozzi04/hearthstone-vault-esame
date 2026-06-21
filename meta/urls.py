from django.urls import path

from .views import MetaTierListView

app_name = "meta"

urlpatterns = [
    path("", MetaTierListView.as_view(), name="meta_tier_list"),
]
