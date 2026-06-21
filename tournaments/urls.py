from django.urls import path

from .views import (
    TournamentBracketView,
    TournamentDetailView,
    TournamentListView,
    TournamentMatchDetailView,
    duel_create,
    tournament_join,
    tournament_match_ban,
    tournament_match_message,
    tournament_match_score,
    tournament_register,
    tournament_winner,
)

app_name = "tournaments"

urlpatterns = [
    path("", TournamentListView.as_view(), name="tournament_list"),
    path("<int:pk>/", TournamentDetailView.as_view(), name="tournament_detail"),
    path("<int:pk>/bracket/", TournamentBracketView.as_view(), name="tournament_bracket"),
    path("<int:pk>/iscriviti/", tournament_register, name="tournament_register"),
    path("<int:pk>/join/", tournament_join, name="tournament_join"),
    path("<int:pk>/winner/", tournament_winner, name="tournament_winner"),
    path("nuovo-duello/", duel_create, name="duel_create"),
    path("match/<int:pk>/", TournamentMatchDetailView.as_view(), name="tournament_match_detail"),
    path("match/<int:pk>/score/", tournament_match_score, name="tournament_match_score"),
    path("match/<int:pk>/ban/", tournament_match_ban, name="tournament_match_ban"),
    path("match/<int:pk>/chat/", tournament_match_message, name="tournament_match_message"),
]
