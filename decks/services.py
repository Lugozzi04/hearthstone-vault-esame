# Servizio per la creazione e validazione dei mazzi.
# La funzione principale è create_deck_from_code():
# 1. Decodifica il deck code (eroe, formato, carte)
# 2. Verifica che ogni carta esista nel DB e sia legale
# 3. Crea il mazzo con le sue DeckCard in una transazione atomica
#    (se una carta fallisce, l'intero mazzo viene rollbackato)

from django.core.exceptions import ValidationError
from django.db import transaction

from cards.services import (
    decklist_from_deck_code,
    infer_deck_format_from_cards,
    is_card_legal_for_class,
    is_wild_card,
    parse_deckstring_to_card_data,
    resolve_cards_from_dbf_ids,
)

from .models import Deck, DeckCard

#usato da tier list e tornei
def build_decklists(deck_codes):
    decklists = []
    for index, code in enumerate(deck_codes, start=1):
        if not code:
            continue
        try:
            decklist = decklist_from_deck_code(code)
        except (ValidationError, ValueError):
            decklist = {"code": code, "hero_class": "", "format": "", "cards": []}
        decklist["index"] = index
        decklists.append(decklist)
    return decklists


def validate_deck_code_data(deck_code):
    """Valida un deck code completo e restituisce i dati utili."""
    try:
        parsed = parse_deckstring_to_card_data(deck_code.strip())
    except (ValidationError, ValueError) as exc:
        raise ValidationError(" ".join(getattr(exc, "messages", [])) or str(exc))

    if parsed.format not in {"STANDARD", "WILD"}:
        raise ValidationError("Sono supportati solo deck Standard e Wild.")
    if parsed.sideboards:
        raise ValidationError("I sideboard non sono ancora supportati.")

    cards, missing = resolve_cards_from_dbf_ids(parsed.cards)
    if missing:
        raise ValidationError(f"Alcuni DBF id non sono presenti nel database locale: {missing[0]}")

    total_cards = sum(copies for _card, copies in cards)
    if total_cards != 30:
        raise ValidationError(f"Il mazzo deve contenere esattamente 30 carte (ne ha {total_cards}).")

    for card, copies in cards:
        if not is_wild_card(card) or not is_card_legal_for_class(card, parsed.hero_class):
            raise ValidationError(f"La carta {card.name} non è valida per la classe del mazzo.")
        max_copies = 1 if (card.rarity or "").upper() == "LEGENDARY" or card.elite else 2
        if copies > max_copies:
            raise ValidationError(f"La carta {card.name} consente al massimo {max_copies} copia/e.")

    deck_format = infer_deck_format_from_cards([card for card, _copies in cards])
    return parsed, cards, deck_format


def create_deck_from_code(owner, cleaned_data):
    deck_code = cleaned_data["deck_code"].strip()
    parsed, cards, deck_format = validate_deck_code_data(deck_code)

    with transaction.atomic():
        deck = Deck.objects.create(
            owner=owner,
            title=cleaned_data["title"].strip(),
            hero_class=parsed.hero_class,
            format=deck_format,
            description=cleaned_data["description"],
        )
        for card, copies in cards:
            entry = DeckCard(deck=deck, card=card, copies=copies)
            entry.full_clean()
            entry.save()
    return deck
