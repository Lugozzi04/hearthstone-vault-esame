from django.views.generic import CreateView, TemplateView

from cards.models import Card
from decks.models import Deck, DeckComment, DeckLike
from meta.models import MetaTierEntry
from cards.services import legal_cards_queryset_q

from .forms import HearthstoneUserCreationForm


class HomeView(TemplateView):
    template_name = "home/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        featured_decks = list(
            Deck.objects.select_related("owner")
            .prefetch_related("entries__card")
            .order_by("-updated_at")[:6]
        )
        featured_meta = (
            MetaTierEntry.objects.filter(is_active=True)
            .select_related("deck", "deck__owner")
            .order_by("tier", "sort_order", "title")[:8]
        )

        last_user_deck = None
        last_user_like = None
        last_user_comment = None
        if self.request.user.is_authenticated:
            last_user_deck = (
                Deck.objects.filter(owner=self.request.user)
                .select_related("owner")
                .prefetch_related("entries__card")
                .order_by("-updated_at", "-created_at")
                .first()
            )
            last_user_like = (
                DeckLike.objects.filter(user=self.request.user)
                .select_related("deck", "deck__owner")
                .order_by("-created_at")
                .first()
            )
            last_user_comment = (
                DeckComment.objects.filter(author=self.request.user)
                .select_related("deck", "deck__owner")
                .order_by("-created_at")
                .first()
            )

        ctx.update({
            "card_count": Card.objects.count(),
            "standard_count": Card.objects.filter(legal_cards_queryset_q("STANDARD")).count(),
            "wild_count": Card.objects.filter(legal_cards_queryset_q("WILD")).count(),
            "deck_count": Deck.objects.count(),
            "my_deck_count": Deck.objects.filter(owner=self.request.user).count()
            if self.request.user.is_authenticated
            else 0,
            "meta_count": MetaTierEntry.objects.filter(is_active=True).count(),
            "featured_decks": featured_decks,
            "featured_meta": featured_meta,
            "last_user_deck": last_user_deck,
            "last_user_like": last_user_like,
            "last_user_comment": last_user_comment,
        })
        return ctx


class UserCreateView(CreateView):
    form_class = HearthstoneUserCreationForm
    template_name = "home/user_create.html"
    success_url = "/login/"
