# Servizio per la validazione e gestione delle carte Hearthstone.
# Contiene le regole di legalità (Standard/Wild), la decodifica
# dei deck code, e le funzioni di utilità per classi, set e formati.
# Il cuore è parse_deckstring_to_card_data() che trasforma un
# deck code in una lista di carte verificata contro il DB locale.

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable

from django.core.exceptions import ValidationError
from django.db.models import Q
from hearthstone.deckstrings import Deck as DeckStringDeck
from hearthstone.deckstrings import FormatType, write_deckstring


CONSTRUCTED_CARD_TYPES = frozenset(
    {"MINION", "SPELL", "WEAPON", "LOCATION", "HERO"}
)

COSMETIC_SETS = frozenset({"HERO_SKINS"})

STANDARD_SET_CODES = frozenset(
    {"CORE", "EMERALD_DREAM", "THE_LOST_CITY", "TIME_TRAVEL", "CATACLYSM"}
)

STANDARD_EVENT_PREFIXES = ("CATA_", "EDR_", "TLC_", "TIME_")

SET_ORDER = [
    "CORE",
    "EMERALD_DREAM",
    "THE_LOST_CITY",
    "TIME_TRAVEL",
    "CATACLYSM",
]

SET_LABELS = {
    "CORE": "Core",
    "EMERALD_DREAM": "Into the Emerald Dream",
    "THE_LOST_CITY": "The Lost City of Un'Goro",
    "TIME_TRAVEL": "Across the Timeways",
    "CATACLYSM": "Cataclysm",
    "EVENT": "Event",
    "HERO_SKINS": "Hero skins",
    "LEGACY": "Legacy",
    "VANILLA": "Vanilla",
    "PLACEHOLDER_202204": "Core legacy",
    "SPACE": "The Great Dark Beyond",
    "WILD_WEST": "Wild West",
    "WHIZBANGS_WORKSHOP": "Whizbang's Workshop",
    "ISLAND_VACATION": "Perils in Paradise",
    "WONDERS": "Wonders",
    "BATTLE_OF_THE_BANDS": "Festival of Legends",
    "TB": "Tavern Brawl",
    "BATTLEGROUNDS": "Battlegrounds",
    "LETTUCE": "Lettuce",
    "CREDITS": "Credits",
}

CARD_CLASS_LABELS = {
    "NEUTRAL": "Neutrale",
    "DEMONHUNTER": "Demon Hunter",
    "DRUID": "Druido",
    "HUNTER": "Cacciatore",
    "MAGE": "Mago",
    "PALADIN": "Paladino",
    "PRIEST": "Sacerdote",
    "ROGUE": "Ladro",
    "SHAMAN": "Sciamano",
    "WARLOCK": "Stregone",
    "WARRIOR": "Guerriero",
    "DEATHKNIGHT": "Death Knight",
}

FORMAT_TO_DECKSTRING = {
    "STANDARD": FormatType.FT_STANDARD,
    "WILD": FormatType.FT_WILD,
    "CLASSIC": FormatType.FT_CLASSIC,
    "TWIST": FormatType.FT_TWIST,
}

DECKSTRING_TO_FORMAT = {value: key for key, value in FORMAT_TO_DECKSTRING.items()}

EVENT_PREFIX_TO_SET = {
    "CATA_": "CATACLYSM",
    "EDR_": "EMERALD_DREAM",
    "TLC_": "THE_LOST_CITY",
    "TIME_": "TIME_TRAVEL",
}


@dataclass(frozen=True)
class ParsedDeckstring:
    hero_dbf_id: int
    hero_class: str
    format: str
    cards: list[tuple[int, int]]
    sideboards: list[tuple[int, int, int]]


def normalize_set_code(card) -> str:
    set_name = getattr(card, "set_name", "") or ""
    if set_name == "EVENT":
        card_id = getattr(card, "card_id", "") or ""
        for prefix, mapped in EVENT_PREFIX_TO_SET.items():
            if card_id.startswith(prefix):
                return mapped
    return set_name


def display_set_label(card) -> str:
    return SET_LABELS.get(normalize_set_code(card), normalize_set_code(card).replace("_", " ").title() or "-")


def display_card_class(card) -> str:
    classes = list(getattr(card, "classes", []) or [])
    if classes:
        labels = [CARD_CLASS_LABELS.get(value, value.title()) for value in classes]
        return " / ".join(labels)
    card_class = getattr(card, "card_class", "") or "NEUTRAL"
    return CARD_CLASS_LABELS.get(card_class, card_class.title())


def card_sort_key(card) -> tuple:
    set_code = normalize_set_code(card)
    try:
        set_rank = SET_ORDER.index(set_code)
    except ValueError:
        set_rank = len(SET_ORDER)
    cost = getattr(card, "cost", None)
    cost_rank = 99 if cost is None else cost
    name = (getattr(card, "name", "") or "").lower()
    return (set_rank, set_code, cost_rank, name)


def is_constructed_card(card) -> bool:
    return bool(
        getattr(card, "collectible", False)
        and getattr(card, "card_type", "") in CONSTRUCTED_CARD_TYPES
        and getattr(card, "set_name", "") not in COSMETIC_SETS
    )


def is_standard_card(card) -> bool:
    if not is_constructed_card(card):
        return False
    set_name = getattr(card, "set_name", "") or ""
    if set_name in STANDARD_SET_CODES:
        return True
    if set_name != "EVENT":
        return False
    card_id = getattr(card, "card_id", "") or ""
    return any(card_id.startswith(prefix) for prefix in STANDARD_EVENT_PREFIXES)


def is_wild_card(card) -> bool:
    return is_constructed_card(card)


def is_card_legal_for_format(card, deck_format: str) -> bool:
    deck_format = (deck_format or "").upper()
    if deck_format == "STANDARD":
        return is_standard_card(card)
    if deck_format == "WILD":
        return is_wild_card(card)
    return is_constructed_card(card)


def is_card_legal_for_deck(card, deck) -> bool:
    return is_card_legal_for_class(card, deck.hero_class) and is_card_legal_for_format(
        card, deck.format
    )


def is_card_legal_for_class(card, hero_class: str) -> bool:
    hero_class = (hero_class or "").upper()
    if not hero_class:
        return False
    classes = [cls for cls in getattr(card, "classes", []) or [] if cls]
    if classes:
        return hero_class in classes
    card_class = (getattr(card, "card_class", "") or "").upper()
    return card_class in {"NEUTRAL", hero_class}


def infer_deck_format_from_cards(cards: Iterable) -> str:
    deck_format = "STANDARD"
    for card in cards:
        if not is_wild_card(card):
            raise ValidationError(f"La carta {getattr(card, 'name', 'sconosciuta')} non è valida.")
        if not is_standard_card(card):
            deck_format = "WILD"
    return deck_format


def recalculate_deck_format(deck) -> str:
    from decks.models import Deck

    cards = [entry.card for entry in deck.entries.select_related("card").all()]
    deck_format = infer_deck_format_from_cards(cards)
    Deck.objects.filter(pk=deck.pk).update(format=deck_format)
    deck.format = deck_format
    return deck_format


def legal_cards_for_class_q(hero_class: str):
    hero_class = (hero_class or "").upper()
    return (
        Q(card_class=hero_class)
        | Q(card_class="NEUTRAL", classes_text="")
        | Q(classes_text__contains=f",{hero_class},")
    )


def format_to_deckstring_format(deck_format: str) -> FormatType:
    deck_format = (deck_format or "").upper()
    return FORMAT_TO_DECKSTRING.get(deck_format, FormatType.FT_UNKNOWN)


def deckstring_format_to_model_format(deck_format: FormatType) -> str:
    return DECKSTRING_TO_FORMAT.get(deck_format, "")


def legal_cards_queryset_q(deck_format: str):
    from django.db.models import Q

    deck_format = (deck_format or "").upper()
    base = Q(collectible=True) & Q(card_type__in=CONSTRUCTED_CARD_TYPES)
    if deck_format == "STANDARD":
        event_q = (
            Q(set_name="EVENT")
            & (
                Q(card_id__startswith="CATA_")
                | Q(card_id__startswith="EDR_")
                | Q(card_id__startswith="TLC_")
                | Q(card_id__startswith="TIME_")
            )
        )
        return base & (Q(set_name__in=STANDARD_SET_CODES) | event_q)
    if deck_format == "WILD":
        return base & ~Q(set_name__in=COSMETIC_SETS)
    return base


def hero_dbf_id_for_class(hero_class: str) -> int:
    from cards.models import Card

    hero_class = (hero_class or "").upper()
    hero_qs = (
        Card.objects.filter(
            card_type="HERO",
            collectible=True,
            card_class=hero_class,
            set_name="HERO_SKINS",
        )
        .only("card_id", "dbf_id", "name")
        .order_by("card_id")
    )
    for hero in hero_qs:
        if re.fullmatch(r"HERO_\d+", hero.card_id):
            if hero.dbf_id is None:
                break
            return hero.dbf_id
    raise ValidationError(f"Impossibile trovare l'eroe base per {hero_class}.")


def hero_card_for_class(hero_class: str):
    from cards.models import Card

    dbf_id = hero_dbf_id_for_class(hero_class)
    return Card.objects.get(dbf_id=dbf_id)


def deck_to_deckstring(deck) -> str:
    cards = []
    for entry in deck.entries.select_related("card").all():
        if entry.card.dbf_id is None:
            raise ValidationError(f"La carta {entry.card.name} non ha un DBF id.")
        cards.append((entry.card.dbf_id, entry.copies))

    hero_dbf_id = hero_dbf_id_for_class(deck.hero_class)
    deckstring_deck = DeckStringDeck()
    deckstring_deck.cards = cards
    deckstring_deck.heroes = [hero_dbf_id]
    deckstring_deck.format = format_to_deckstring_format(deck.format)
    return deckstring_deck.as_deckstring


def parse_deckstring_to_card_data(deckstring: str) -> ParsedDeckstring:
    deckstring_deck = DeckStringDeck.from_deckstring(deckstring.strip())
    if not deckstring_deck.heroes:
        raise ValidationError("Il deck code non contiene un eroe valido.")

    hero_dbf_id = deckstring_deck.heroes[0]
    deck_format = deckstring_format_to_model_format(deckstring_deck.format)

    from cards.models import Card

    hero = Card.objects.filter(dbf_id=hero_dbf_id).first()
    if hero is None:
        raise ValidationError("L'eroe del deck code non è presente nel database locale.")

    return ParsedDeckstring(
        hero_dbf_id=hero_dbf_id,
        hero_class=hero.card_class,
        format=deck_format,
        cards=deckstring_deck.cards,
        sideboards=deckstring_deck.sideboards,
    )


def resolve_cards_from_dbf_ids(dbf_cards: Iterable[tuple[int, int]]):
    from cards.models import Card

    ids = [dbf_id for dbf_id, _ in dbf_cards]
    cards_by_dbf = {card.dbf_id: card for card in Card.objects.filter(dbf_id__in=ids)}
    resolved = []
    missing = []
    for dbf_id, count in dbf_cards:
        card = cards_by_dbf.get(dbf_id)
        if card is None:
            missing.append(dbf_id)
            continue
        resolved.append((card, count))
    return resolved, missing


def decklist_from_deck_code(deck_code: str) -> dict:
    parsed = parse_deckstring_to_card_data(deck_code)
    cards, missing = resolve_cards_from_dbf_ids(parsed.cards)
    if missing:
        raise ValidationError(f"Alcuni DBF id non sono presenti nel database locale: {missing[0]}")

    cards = sorted(cards, key=lambda item: ((item[0].cost or 0), item[0].name.lower()))
    return {
        "code": deck_code,
        "hero_class": parsed.hero_class,
        "class_label": CARD_CLASS_LABELS.get(parsed.hero_class, parsed.hero_class.title()),
        "format": parsed.format,
        "cards": cards,
    }
