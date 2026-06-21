from django.db import models

from cards.models import CardClass


class TierLevel(models.TextChoices):
    S = "S", "Tier S"
    A = "A", "Tier A"
    B = "B", "Tier B"
    C = "C", "Tier C"
    D = "D", "Tier D"


class MetaTierEntry(models.Model):
    tier = models.CharField(max_length=1, choices=TierLevel.choices, db_index=True)
    title = models.CharField(max_length=160)
    deck_code = models.TextField(blank=True)
    deck = models.ForeignKey(
        "decks.Deck",
        on_delete=models.SET_NULL,
        related_name="meta_entries",
        blank=True,
        null=True,
    )
    hero_class = models.CharField(
        max_length=16,
        choices=[choice for choice in CardClass.choices if choice[0] != CardClass.NEUTRAL],
        blank=True,
        default="",
    )
    archetype = models.CharField(max_length=160, blank=True)
    notes = models.TextField(blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mazzi_metatierentry'
        ordering = ["tier", "sort_order", "title"]

    def __str__(self):
        return f"{self.tier} - {self.title}"

    @property
    def effective_deck_code(self):
        if self.deck_code:
            return self.deck_code
        if self.deck:
            from cards.services import deck_to_deckstring

            return deck_to_deckstring(self.deck)
        return ""

    @property
    def source_label(self):
        """Etichetta per mostrare la fonte (deck collegato o solo codice)."""
        if self.deck_id:
            return "Deck collegato"
        return "Solo codice"

    @property
    def decklists(self):
        """Lista delle decklist generate dal deck code."""
        code = self.effective_deck_code
        if not code:
            return []
        from decks.services import build_decklists
        return build_decklists([code])

    def save(self, *args, **kwargs):
        if self.deck and not self.title:
            self.title = self.deck.title
        if self.deck and not self.hero_class:
            self.hero_class = self.deck.hero_class
        super().save(*args, **kwargs)
