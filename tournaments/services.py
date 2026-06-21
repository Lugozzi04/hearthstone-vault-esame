from django.core.exceptions import ValidationError
from django.db import transaction

from tournaments.models import MatchStatus, TournamentMatch, TournamentStatus


def required_wins(best_of):
    return best_of // 2 + 1


def is_power_of_two(value):
    return value > 1 and value & (value - 1) == 0


def build_initial_bracket(tournament):
    if tournament.matches.exists():
        raise ValidationError("Il bracket e gia stato generato.")

    registrations = list(tournament.registrations.select_related("user").order_by("created_at"))
    if len(registrations) < 2:
        raise ValidationError("Servono almeno 2 iscritti per generare il bracket.")

    with transaction.atomic():
        create_round_matches(tournament, registrations, 1)
        tournament.status = TournamentStatus.ONGOING
        tournament.save(update_fields=["status", "updated_at"])


def create_round_matches(tournament, players, round_number):
    matches = []
    match_number = 1
    players = list(players)

    while len(players) >= 2:
        player1 = players.pop(0)
        player2 = players.pop(0)
        matches.append(
            TournamentMatch(
                tournament=tournament,
                round_number=round_number,
                match_number=match_number,
                player1=player1,
                player2=player2,
            )
        )
        match_number += 1

    if players:
        bye_player = players.pop(0)
        matches.append(
            TournamentMatch(
                tournament=tournament,
                round_number=round_number,
                match_number=match_number,
                player1=bye_player,
                player2=None,
                player1_score=required_wins(tournament.best_of),
                player2_score=0,
                status=MatchStatus.DONE,
                winner=bye_player,
            )
        )

    TournamentMatch.objects.bulk_create(matches)


def update_tournament_match_result(match, player1_score, player2_score, reporter):
    old_winner_id = match.winner_id
    match.player1_score = player1_score
    match.player2_score = player2_score
    match.reported_by = reporter
    wins_needed = required_wins(match.tournament.best_of)

    if player1_score >= wins_needed and player1_score > player2_score:
        match.winner = match.player1
        match.status = MatchStatus.DONE
    elif player2_score >= wins_needed and player2_score > player1_score:
        match.winner = match.player2
        match.status = MatchStatus.DONE
    else:
        match.winner = None
        match.status = MatchStatus.REPORTED

    match.save()
    if match.status != MatchStatus.DONE:
        delete_future_rounds(match.tournament, match.round_number)
        return

    # Se è un duello, aggiorna il torneo
    if match.tournament.is_duel and match.winner:
        match.tournament.winner = match.winner.user
        match.tournament.status = TournamentStatus.FINISHED
        match.tournament.save(update_fields=["winner", "status"])

    if old_winner_id and old_winner_id != match.winner_id:
        delete_future_rounds(match.tournament, match.round_number)
    create_next_round_if_ready(match.tournament, match.round_number)


def advance_winner(match):
    if match.tournament.is_duel:
        return
    create_next_round_if_ready(match.tournament, match.round_number)


def delete_future_rounds(tournament, round_number):
    TournamentMatch.objects.filter(tournament=tournament, round_number__gt=round_number).delete()
    if tournament.status == TournamentStatus.FINISHED:
        tournament.status = TournamentStatus.ONGOING
        tournament.save(update_fields=["status", "updated_at"])


def create_next_round_if_ready(tournament, round_number):
    if tournament.is_duel:
        return  # I duelli hanno un solo match, niente round successivi
    if TournamentMatch.objects.filter(tournament=tournament, round_number__gt=round_number).exists():
        return

    current_round = list(
        TournamentMatch.objects.filter(tournament=tournament, round_number=round_number)
        .select_related("winner")
        .order_by("match_number")
    )
    if not current_round:
        return
    if any(match.status != MatchStatus.DONE or not match.winner_id for match in current_round):
        return

    winners = [match.winner for match in current_round]
    if len(winners) == 1:
        tournament.status = TournamentStatus.FINISHED
        tournament.save(update_fields=["status", "updated_at"])
        return

    create_round_matches(tournament, winners, round_number + 1)


def bracket_round_sections(tournament):
    round_map = {}
    matches = (
        tournament.matches.select_related("player1", "player2", "winner")
        .order_by("round_number", "match_number")
    )
    for match in matches:
        round_map.setdefault(match.round_number, []).append(match)
    return [
        {"round": round_number, "matches": round_matches}
        for round_number, round_matches in sorted(round_map.items())
    ]
