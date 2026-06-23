from django import forms
from django.core.exceptions import ValidationError

from home.mixins import BootstrapFormMixin
from decks.services import validate_deck_code_data

from .models import TournamentMessage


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
        validate_deck_code_data(value)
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
        classes = [
            validate_deck_code_data(code)[0].hero_class
            for code in deck_codes
            if code
        ]
        if len(classes) != len(set(classes)):
            raise ValidationError("I deck devono essere di classi diverse.")
        return cleaned


class TournamentRegistrationForm(ThreeDeckCodesForm):
    pass


class DuelCreateForm(ThreeDeckCodesForm):
    title = forms.CharField(label="Titolo sfida", max_length=160)
    description = forms.CharField(label="Descrizione", widget=forms.Textarea(attrs={"rows": 3}), required=False)


class DuelJoinForm(ThreeDeckCodesForm):
    pass


class MatchScoreForm(BootstrapFormMixin, forms.Form):
    player1_score = forms.IntegerField(label="Score player 1", min_value=0, max_value=2)
    player2_score = forms.IntegerField(label="Score player 2", min_value=0, max_value=2)

    def clean(self):
        cleaned = super().clean()
        score1 = cleaned.get("player1_score")
        score2 = cleaned.get("player2_score")
        if score1 is None or score2 is None:
            return cleaned

        if max(score1, score2) != 2 or score1 == score2:
            raise ValidationError("Il vincitore deve raggiungere 2 vittorie.")
        return cleaned


class DeckBanForm(BootstrapFormMixin, forms.Form):
    banned_deck = forms.ChoiceField(
        label="Mazzo da bannare",
        choices=[("1", "Deck 1"), ("2", "Deck 2"), ("3", "Deck 3")],
    )


class TournamentMessageForm(BootstrapFormMixin, forms.ModelForm):
    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("body") and not cleaned.get("image"):
            raise ValidationError("Scrivi un messaggio o allega un'immagine.")
        return cleaned

    class Meta:
        model = TournamentMessage
        fields = ["body", "image"]
        widgets = {
            "body": forms.Textarea(attrs={"rows": 2, "placeholder": "Scrivi in chat"}),
        }
