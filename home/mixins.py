# Mixin per applicare classi Bootstrap ai campi dei form.
# Aggiunge automaticamente "form-control", "form-select" o
# "form-check-input" a ogni widget del form, in base al tipo.
# Usato da tutti i form del sito per avere uno stile uniforme.

from django import forms


class BootstrapFormMixin:
    """Aggiunge classi CSS Bootstrap ai widget del form."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            existing = widget.attrs.get("class", "")
            # Checkbox: classe form-check-input
            if isinstance(widget, (forms.CheckboxInput, forms.CheckboxSelectMultiple)):
                widget.attrs["class"] = (existing + " form-check-input").strip()
            # Select: classe form-select
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs["class"] = (existing + " form-select").strip()
            # Tutti gli altri: form-control
            else:
                widget.attrs["class"] = (existing + " form-control").strip()
