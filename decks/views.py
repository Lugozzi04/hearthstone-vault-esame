# Viste per la gestione dei mazzi (galleria, creazione, dettaglio).
# Usa CBV Django (ListView, DetailView, FormView) con mixin
# LoginRequiredMixin per proteggere le viste di scrittura.
# Le operazioni distruttive (eliminazione, like, commenti)
# sono FBV decorate con @login_required
# per garantire che vengano eseguite solo da utenti autenticati
# e tramite richieste POST (protezione CSRF).

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import DetailView, FormView, ListView

from cards.models import CardClass
from home.pagination import paginate_section
from meta.models import MetaTierEntry

from .forms import DeckCommentForm, DeckPublishForm
from .models import Deck, DeckComment, DeckLike
from .services import build_decklists, create_deck_from_code


class DeckGalleryView(ListView):
    """Galleria pubblica dei mazzi, con ricerca testuale e filtro per classe.
    Paginazione: 12 mazzi per pagina."""

    model = Deck
    template_name = "decks/deck_gallery.html"
    context_object_name = "decks"
    paginate_by = 12

    def get_queryset(self):
        qs = Deck.objects.select_related("owner").prefetch_related("entries__card")
        # Ricerca testuale su titolo, descrizione e username del proprietario
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(owner__username__icontains=q)
            )
        # Filtro per classe eroe (MAGE, WARRIOR, ecc.)
        hero_class = self.request.GET.get("class", "").strip()
        if hero_class:
            qs = qs.filter(hero_class=hero_class)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Esclude NEUTRAL dalla lista delle classi filtrabili
        ctx["available_classes"] = [
            choice for choice in CardClass.choices if choice[0] != CardClass.NEUTRAL
        ]
        ctx["selected_class"] = self.request.GET.get("class", "")
        # Parametri GET da passare al paginatore (senza "page" per non duplicarlo)
        query_params = self.request.GET.copy()
        query_params.pop("page", None)
        ctx["page_query"] = query_params.urlencode()
        return ctx


class MyDecksView(LoginRequiredMixin, ListView):
    """Lista dei mazzi creati dall'utente corrente."""

    model = Deck
    template_name = "decks/my_decks.html"
    context_object_name = "decks"
    paginate_by = 8

    def get_queryset(self):
        return Deck.objects.filter(owner=self.request.user).select_related("owner").prefetch_related(
            "entries__card"
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["deck_count"] = self.get_queryset().count()
        return ctx


class DeckCreateView(LoginRequiredMixin, FormView):
    """Form per creare un mazzo da deck code.
    La validazione del code e la creazione delle DeckCard
    sono delegate a create_deck_from_code() in decks/services.py."""

    form_class = DeckPublishForm
    template_name = "decks/deck_form.html"

    def form_valid(self, form):
        try:
            deck = create_deck_from_code(self.request.user, form.cleaned_data)
        except (ValidationError, ValueError) as exc:
            form.add_error("deck_code", " ".join(getattr(exc, "messages", [])) or str(exc))
            return self.form_invalid(form)

        messages.success(self.request, "Mazzo creato con successo.")
        return redirect("decks:deck_detail", pk=deck.pk)


@login_required
def deck_delete(request, pk):
    deck = get_object_or_404(Deck.objects.select_related("owner"), pk=pk)
    if deck.owner_id != request.user.id:
        raise PermissionDenied
    if request.method == "POST":
        deck_title = deck.title
        MetaTierEntry.objects.filter(deck=deck).delete()
        deck.delete()
        messages.success(request, f"Mazzo {deck_title} eliminato.")
    return redirect("decks:my_decks")


@login_required
def add_deck_comment(request, pk):
    deck = get_object_or_404(Deck, pk=pk)
    if request.method == "POST":
        form = DeckCommentForm(request.POST)
        if form.is_valid():
            DeckComment.objects.create(deck=deck, author=request.user, body=form.cleaned_data["body"].strip())
            messages.success(request, "Commento aggiunto.")
        else:
            messages.error(request, "Il commento non è valido.")
    return redirect("decks:deck_detail", pk=deck.pk)


@login_required
def toggle_deck_like(request, pk):
    deck = get_object_or_404(Deck, pk=pk)
    if request.method == "POST":
        like, created = DeckLike.objects.get_or_create(deck=deck, user=request.user)
        if created:
            messages.success(request, "Like aggiunto.")
        else:
            like.delete()
            messages.info(request, "Like rimosso.")
    return redirect("decks:deck_detail", pk=deck.pk)


class DeckDetailView(DetailView):
    """Pagina di dettaglio di un mazzo: lista carte, commenti, like, curva di mana.
    Mostra il pulsante elimina solo se l'utente è il proprietario."""

    model = Deck
    template_name = "decks/deck_detail.html"

    def get_queryset(self):
        # Seleziona owner e profilo, precarica carte, commenti e like
        return Deck.objects.select_related("owner", "owner__profile").prefetch_related(
            "entries__card",
            "comments__author__profile",
            "likes",
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        deck = self.object

        # Paginazione dei commenti: 5 per pagina, gestita da paginate_section
        comments_qs = deck.comments.select_related("author", "author__profile").order_by("-created_at")
        comments_page = paginate_section(self.request, comments_qs, 5, "comments_page", "comments")
        ctx["can_delete_deck"] = self.request.user.is_authenticated and deck.owner_id == self.request.user.id
        ctx["comments_page"] = comments_page
        ctx["comments"] = comments_page.object_list
        ctx["comment_form"] = DeckCommentForm()
        ctx["comment_count"] = comments_qs.count()
        ctx["like_count"] = deck.likes.count()
        # Verifica se l'utente corrente ha già messo like
        ctx["user_has_liked"] = (
            deck.likes.filter(user=self.request.user).exists()
            if self.request.user.is_authenticated
            else False
        )

        # Curva di mana: distribuzione delle carte per costo
        curve = deck.mana_curve()
        ctx["curve"] = curve
        ctx["curve_items"] = sorted(curve.items())

        # Deck code e decklist formattata per il template
        ctx["deck_code"] = deck.deck_code
        ctx["decklists"] = build_decklists([deck.deck_code])
        return ctx
