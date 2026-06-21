# Viste per il catalogo carte e la ricerca.
# CardListView gestisce la ricerca testuale e i filtri
# (classe, costo, rarità, espansione, formato Standard/Wild).
# Il filtro predefinito è STANDARD per mostrare solo le carte giocabili.

from django.db.models import Q
from django.views.generic import DetailView, ListView

from cards.services import legal_cards_queryset_q

from .forms import CardFilterForm
from .models import Card


class CardListView(ListView):
    """Catalogo carte con ricerca testuale e filtri multipli.
    Il formato predefinito è STANDARD; si può passare a WILD
    per vedere tutte le carte collezionabili."""

    model = Card
    template_name = "cards/card_list.html"
    context_object_name = "cards"
    paginate_by = 24

    def get_filter_form(self):
        if hasattr(self, "filter_form"):
            return self.filter_form
        filter_data = self.request.GET.copy()
        filter_data.setdefault("deck_format", "STANDARD")
        self.filter_form = CardFilterForm(filter_data or None, initial={"deck_format": "STANDARD"})
        return self.filter_form

    def get_queryset(self):
        qs = Card.objects.all().order_by("card_class", "cost", "name")
        filter_form = self.get_filter_form()
        if filter_form.is_valid():
            data = filter_form.cleaned_data
            qs = qs.filter(legal_cards_queryset_q(data.get("deck_format") or "STANDARD"))
            q = data.get("q")
            if q:
                qs = qs.filter(Q(name__icontains=q) | Q(text__icontains=q) | Q(flavor__icontains=q))
            if data.get("card_class"):
                qs = qs.filter(card_class=data["card_class"])
            if data.get("card_type"):
                qs = qs.filter(card_type=data["card_type"])
            if data.get("cost") is not None:
                qs = qs.filter(cost=data["cost"])
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["filter_form"] = self.get_filter_form()
        query_params = self.request.GET.copy()
        query_params.pop("page", None)
        ctx["page_query"] = query_params.urlencode()
        return ctx


class CardDetailView(DetailView):
    model = Card
    template_name = "cards/card_detail.html"
    slug_field = "card_id"
    slug_url_kwarg = "card_id"
    context_object_name = "card"

    def get_queryset(self):
        return Card.objects.filter(legal_cards_queryset_q("WILD"))

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["related_decks"] = list(
            self.object.decks.all().select_related("owner").order_by("-updated_at")[:8]
        )
        return ctx
