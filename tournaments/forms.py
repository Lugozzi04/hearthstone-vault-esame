from django import forms
from django.core.exceptions import ValidationError

from home.mixins import BootstrapFormMixin
from cards.services import parse_deckstring_to_card_data

from .models import TournamentMessage, TournamentType


def validate_battle_tag(value):
    value = (value or "").strip()
    if "#" not in value or len(value) < 4:
        raise ValidationError("Inserisci il BattleTag nel formato Nome#1234.")
    return value


def validate_deck_code(value):
    value = (value or "").strip()
    if not value:
        raise ValidationError("Questo deck code è obbligatorio.")
    try:
        parse_deckstring_to_card_data(value)
    except (ValidationError, ValueError) as exc:
        raise ValidationError(" ".join(getattr(exc, "messages", [])) or str(exc))
    return value


class ThreeDeckCodesForm(BootstrapFormMixin, forms.Form):
    battle_tag = forms.CharField(label="BattleTag Hearthstone")
    deck_code_1 = forms.CharField(label="Deck code 1", widget=forms.Textarea(attrs={"rows": 3}))
    deck_code_2 = forms.CharField(label="Deck code 2", widget=forms.Textarea(attrs={"rows": 3}))
    deck_code_3 = forms.CharField(label="Deck code 3", widget=forms.Textarea(attrs={"rows": 3}))

    def clean_battle_tag(self):
        return validate_battle_tag(self.cleaned_data.get("battle_tag"))

    def clean_deck_code_1(self):
        return validate_deck_code(self.cleaned_data.get("deck_code_1"))

    def clean_deck_code_2(self):
        return validate_deck_code(self.cleaned_data.get("deck_code_2"))

    def clean_deck_code_3(self):
        return validate_deck_code(self.cleaned_data.get("deck_code_3"))

    def clean(self):
        cleaned = super().clean()
        deck_codes = [
            cleaned.get("deck_code_1"),
            cleaned.get("deck_code_2"),
            cleaned.get("deck_code_3"),
        ]
        if any(not code for code in deck_codes):
            return cleaned

        classes = []
        for code in deck_codes:
            try:
                classes.append(parse_deckstring_to_card_data(code).hero_class)
            except (ValidationError, ValueError):
                return cleaned

        if len(set(classes)) != 3:
            raise ValidationError("I tre deck devono essere di classi diverse.")
        return cleaned


class TournamentRegistrationForm(ThreeDeckCodesForm):
    pass


class TournamentCreateForm(ThreeDeckCodesForm):
    title = forms.CharField(label="Titolo torneo", max_length=160)
    description = forms.CharField(label="Descrizione", widget=forms.Textarea(attrs={"rows": 3}), required=False)
    max_players = forms.IntegerField(label="Max giocatori", min_value=2, initial=8)
    best_of = forms.IntegerField(label="Best of", min_value=1, initial=3)


class DuelCreateForm(ThreeDeckCodesForm):
    title = forms.CharField(label="Titolo sfida", max_length=160)
    description = forms.CharField(label="Descrizione", widget=forms.Textarea(attrs={"rows": 3}), required=False)


class DuelJoinForm(ThreeDeckCodesForm):
    pass


class TournamentWinnerForm(BootstrapFormMixin, forms.Form):
    def __init__(self, *args, tournament=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tournament:
            users = [
                (reg.user_id, f"@{reg.user.username} ({reg.battle_tag})")
                for reg in tournament.registrations.select_related("user")
            ]
            self.fields["winner"].choices = users

    winner = forms.ChoiceField(label="Vincitore", choices=[])


class MatchScoreForm(BootstrapFormMixin, forms.Form):
    player1_score = forms.IntegerField(label="Score player 1", min_value=0, max_value=3)
    player2_score = forms.IntegerField(label="Score player 2", min_value=0, max_value=3)


class DeckBanForm(BootstrapFormMixin, forms.Form):
    banned_deck = forms.ChoiceField(
        label="Mazzo da bannare",
        choices=[("1", "Deck 1"), ("2", "Deck 2"), ("3", "Deck 3")],
    )


class MessageWithAttachmentForm(BootstrapFormMixin, forms.ModelForm):
    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("body") and not cleaned.get("image"):
            raise ValidationError("Scrivi un messaggio o allega un'immagine.")
        return cleaned


class TournamentMessageForm(MessageWithAttachmentForm):
    class Meta:
        model = TournamentMessage
        fields = ["body", "image"]
        widgets = {
            "body": forms.Textarea(attrs={"rows": 2, "placeholder": "Scrivi in chat"}),
        }
