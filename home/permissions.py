# Gestione permessi e gruppi Django.
# Il gruppo "Helper" dà accesso limitato al pannello admin
# a utenti con is_staff=True che non sono superuser.
# Permessi concessi: gestione tier list + visualizzazione
# mazzi, tornei e match. Utile per moderatori della community.
# I permessi vengono assegnati una volta sola con ensure_default_groups().
# Se il gruppo esiste già, get_or_create lo lascia intatto.

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q

from decks.models import Deck
from meta.models import MetaTierEntry
from tournaments.models import (
    Tournament,
    TournamentMatch,
    TournamentMessage,
    TournamentRegistration,
)


DEFAULT_GROUPS = ("Utente", "Helper")


def ensure_default_groups():
    """Crea i gruppi predefiniti e assegna i permessi al gruppo Helper."""
    for group_name in DEFAULT_GROUPS:
        Group.objects.get_or_create(name=group_name)

    helper_group = Group.objects.get(name="Helper")
    deck_ct = ContentType.objects.get_for_model(Deck)
    meta_ct = ContentType.objects.get_for_model(MetaTierEntry)
    tournament_ct = ContentType.objects.get_for_model(Tournament)
    registration_ct = ContentType.objects.get_for_model(TournamentRegistration)
    match_ct = ContentType.objects.get_for_model(TournamentMatch)
    tournament_message_ct = ContentType.objects.get_for_model(TournamentMessage)
    helper_perms = Permission.objects.filter(
        Q(content_type=meta_ct, codename__in=[
            "add_metatierentry",
            "change_metatierentry",
            "delete_metatierentry",
            "view_metatierentry",
        ])
        | Q(content_type=deck_ct, codename__in=["view_deck"])
        | Q(content_type=tournament_ct, codename__in=["view_tournament", "change_tournament"])
        | Q(content_type=registration_ct, codename__in=["view_tournamentregistration"])
        | Q(content_type=match_ct, codename__in=["view_tournamentmatch", "change_tournamentmatch"])
        | Q(content_type=tournament_message_ct, codename__in=[
            "add_tournamentmessage",
            "change_tournamentmessage",
            "view_tournamentmessage",
        ])
    )
    helper_group.permissions.set(helper_perms)
