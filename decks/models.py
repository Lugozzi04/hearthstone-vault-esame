from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from cards.models import CardClass


class DeckFormat(models.TextChoices):
    STANDARD = "STANDARD", "Standard"
    WILD = "WILD", "Wild"
    TWIST = "TWIST", "Twist"
    CLASSIC = "CLASSIC", "Classic"


class Deck(models.Model):
    MINIMUM_CARDS = 30

    title = models.CharField(max_length=140)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="decks",
    )
    hero_class = models.CharField(
        max_length=16,
        choices=[choice for choice in CardClass.choices if choice[0] != CardClass.NEUTRAL],
        db_index=True,
    )
    format = models.CharField(
        max_length=16,
        choices=DeckFormat.choices,
        default=DeckFormat.STANDARD,
        db_index=True,
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    cards = models.ManyToManyField("cards.Card", through="DeckCard", related_name="decks")

    class Meta:
        db_table = 'mazzi_deck'
        ordering = ["-updated_at", "-created_at"]

    def __str__(self):
        return f"{self.title} - {self.owner.username}"

    @property
    def deck_code(self):
        from cards.services import deck_to_deckstring

        return deck_to_deckstring(self)

    @property
    def total_cards(self):
        return sum(entry.copies for entry in self.entries.select_related("card").all())

    @property
    def unique_cards(self):
        return self.entries.count()

    @property
    def average_cost(self):
        total_cards = self.total_cards
        if total_cards == 0:
            return 0
        weighted = 0
        for entry in self.entries.select_related("card").all():
            cost = entry.card.cost or 0
            weighted += cost * entry.copies
        return round(weighted / total_cards, 2)

    @property
    def has_minimum_cards(self):
        return self.total_cards >= self.MINIMUM_CARDS

    @property
    def like_count(self):
        return self.likes.count()

    @property
    def comment_count(self):
        return self.comments.count()

    def mana_curve(self):
        curve = {slot: 0 for slot in range(11)}
        for entry in self.entries.select_related("card").all():
            cost = entry.card.cost if entry.card.cost is not None else 0
            bucket = min(cost, 10)
            curve[bucket] += entry.copies
        return curve


class DeckCard(models.Model):
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name="entries")
    card = models.ForeignKey("cards.Card", on_delete=models.PROTECT, related_name="deck_entries")
    copies = models.PositiveSmallIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'mazzi_deckcard'
        constraints = [
            models.UniqueConstraint(fields=["deck", "card"], name="unique_card_per_deck")
        ]
        ordering = ["card__cost", "card__name"]

    def __str__(self):
        return f"{self.copies}x {self.card.name} in {self.deck.title}"

    def clean(self):
        super().clean()
        if not self.card_id:
            return
        card = self.card
        from cards.services import is_card_legal_for_class, is_wild_card

        if not is_wild_card(card) or not is_card_legal_for_class(card, self.deck.hero_class):
            raise ValidationError({"card": "Questa carta non è valida per la classe del mazzo."})
        is_legendary = (card.rarity or "").upper() == "LEGENDARY" or card.elite
        max_copies = 1 if is_legendary else 2
        if self.copies > max_copies:
            raise ValidationError(
                {"copies": f"Questa carta consente al massimo {max_copies} copia/e."}
            )


class DeckComment(models.Model):
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="deck_comments",
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mazzi_deckcomment'
        ordering = ["-created_at"]

    def __str__(self):
        return f"Commento di {self.author.username} su {self.deck.title}"


class DeckLike(models.Model):
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name="likes")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="deck_likes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'mazzi_decklike'
        constraints = [
            models.UniqueConstraint(fields=["deck", "user"], name="unique_like_per_deck_user")
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"Like di {self.user.username} su {self.deck.title}"
