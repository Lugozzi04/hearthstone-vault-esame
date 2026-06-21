# Servizio per la gestione dei match e duelli.
# Contiene le funzioni di controllo permessi e logica di ban/score.
# La regola d'accesso: un match è gestibile dal partecipante
# OPPURE da qualsiasi utente con is_staff=True (moderatore/admin).

from django.db.models import Q

from tournaments.models import MatchStatus


def user_can_access_match(user, match):
    """Chiunque sia autenticato può visualizzare un match."""
    return user.is_authenticated


def user_is_match_participant(user, match):
    """Verifica se l'utente è player1 o player2 del match."""
    if not user.is_authenticated:
        return False
    participant_ids = []
    if match.player1_id:
        participant_ids.append(match.player1.user_id)
    if match.player2_id:
        participant_ids.append(match.player2.user_id)
    return user.id in participant_ids


def user_can_manage_match(user, match):
    """Un match è gestibile dal partecipante O dallo staff.
    Questo permette ai moderatori di intervenire su qualsiasi match."""
    return user.is_staff or user_is_match_participant(user, match)


def user_match_side(user, match):
    """Restituisce 'player1' o 'player2' a seconda del lato dell'utente."""
    if match.player1_id and match.player1.user_id == user.id:
        return "player1"
    if match.player2_id and match.player2.user_id == user.id:
        return "player2"
    return ""


def match_user_has_submitted_ban(user, match):
    """Il player1 banna un deck del player2, e viceversa.
    Quindi per sapere se l'utente ha già bannato,
    controlliamo il campo banned_deck dell'AVVERSARIO."""
    side = user_match_side(user, match)
    if side == "player1":
        return bool(match.player2_banned_deck)
    if side == "player2":
        return bool(match.player1_banned_deck)
    return False


def match_bans_complete(match):
    """Entrambi i giocatori hanno scelto il deck da bannare."""
    return bool(match.player1_banned_deck and match.player2_banned_deck)


def save_match_ban(match, user, banned_deck, target=""):
    """Salva il ban di un deck.
    Se l'utente è un giocatore del match, banna automaticamente
    il deck dell'avversario. Se è staff, può scegliere quale
    giocatore colpire tramite il parametro 'target'."""
    if match_bans_complete(match):
        return False, "I ban sono già completati e non possono essere modificati."

    side = user_match_side(user, match)
    field_name = ""
    if side == "player1":
        field_name = "player2_banned_deck"
    elif side == "player2":
        field_name = "player1_banned_deck"
    elif user.is_staff:
        field_name = {"player1": "player1_banned_deck", "player2": "player2_banned_deck"}.get(target, "")

    if not field_name:
        return False, "Ban non disponibile."
    if getattr(match, field_name):
        return False, "Il ban per questo player è già salvato."

    setattr(match, field_name, banned_deck)
    match.save()
    if match_bans_complete(match):
        return True, "Ban completati: entrambi i player hanno bannato un deck."
    return True, "Ban salvato. In attesa del ban dell'altro player."


def user_can_access_duel(user, duel):
    if not user.is_authenticated:
        return False
    return user.id in {duel.created_by_id, duel.opponent_id}


def user_current_tournament_match(user, tournament):
    if not user.is_authenticated:
        return None
    return (
        tournament.matches.filter(Q(player1__user=user) | Q(player2__user=user))
        .exclude(status=MatchStatus.DONE)
        .order_by("round_number", "match_number")
        .first()
    )


def attach_user_matches(tournaments, user):
    tournament_list = list(tournaments)
    if user.is_authenticated:
        for tournament in tournament_list:
            tournament.user_match = user_current_tournament_match(user, tournament)
    return tournament_list


def save_message(form, author, **relations):
    message = form.save(commit=False)
    for field, value in relations.items():
        setattr(message, field, value)
    message.author = author
    message.save()
    return message
