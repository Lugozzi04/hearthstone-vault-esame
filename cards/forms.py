from django import forms

from home.mixins import BootstrapFormMixin

from .models import CardClass, CardType


class CardFilterForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(label="Cerca", required=False)
    card_class = forms.ChoiceField(
        label="Classe",
        required=False,
        choices=[("", "Tutte")] + list(CardClass.choices),
    )
    card_type = forms.ChoiceField(
        label="Tipo",
        required=False,
        choices=[("", "Tutti")] + list(CardType.choices),
    )
    cost = forms.IntegerField(label="Costo", required=False, min_value=0, max_value=20)
    deck_format = forms.ChoiceField(
        label="Formato",
        required=False,
        choices=[("STANDARD", "Standard"), ("WILD", "Wild")],
        initial="STANDARD",
    )
