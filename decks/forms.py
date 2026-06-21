from django import forms

from home.mixins import BootstrapFormMixin


class DeckPublishForm(BootstrapFormMixin, forms.Form):
    deck_code = forms.CharField(
        label="Codice deck",
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text="Incolla un deck code di Hearthstone valido. Il mazzo deve avere almeno 30 carte.",
    )
    title = forms.CharField(label="Nome mazzo")
    description = forms.CharField(
        label="Descrizione",
        widget=forms.Textarea(attrs={"rows": 3}),
    )


class DeckCommentForm(BootstrapFormMixin, forms.Form):
    body = forms.CharField(
        label="Commento",
        widget=forms.Textarea(attrs={"rows": 3}),
    )
