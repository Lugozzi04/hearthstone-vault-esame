# Viste per tornei, duelli, match e bracket.
# La TournamentListView è la più complessa: mostra 6 sezioni paginate
# (tornei aperti, tornei passati, duelli aperti + "i miei" per ognuna).
# I duelli sono tornei con tournament_type=DUEL e max_players=2 —
# condividono lo stesso modello Tournament ma hanno UI semplificata.

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import DetailView, ListView

from decks.services import build_decklists
from home.pagination import paginate_section
from tournaments.matches import (
    attach_user_matches,
    match_bans_complete,
    match_user_has_submitted_ban,
    save_match_ban,
    save_message,
    user_can_access_match,
    user_can_manage_match,
    user_current_tournament_match,
    user_match_side,
)
from tournaments.services import bracket_round_sections, update_tournament_match_result

from .forms import (
    DeckBanForm,
    DuelCreateForm,
    DuelJoinForm,
    MatchScoreForm,
    TournamentCreateForm,
    TournamentMessageForm,
    TournamentRegistrationForm,
    TournamentWinnerForm,
)
from .models import (
    MatchStatus,
    Tournament,
    TournamentMatch,
    TournamentRegistration,
    TournamentStatus,
    TournamentType,
)


class TournamentListView(ListView):
    """Lista tornei e duelli, divisa in sezioni paginate.
    Per ogni utente autenticato mostra anche 'i miei tornei' e 'i miei duelli'.
    attach_user_matches() aggiunge a ogni torneo il match corrente dell'utente."""

    model = Tournament
    template_name = "tournaments/tournament_list.html"
    context_object_name = "tournaments"

    def get_queryset(self):
        return Tournament.objects.all().prefetch_related("registrations")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tournaments = self.get_queryset()

        # Sezione 1: tornei aperti (OPEN, tipo TOURNAMENT)
        open_tournaments_page = paginate_section(
            self.request,
            attach_user_matches(
                tournaments.filter(status=TournamentStatus.OPEN, tournament_type=TournamentType.TOURNAMENT),
                self.request.user,
            ),
            4, "open_tournaments_page", "open-tournaments",
        )
        # Sezione 2: tornei conclusi
        past_tournaments_page = paginate_section(
            self.request,
            attach_user_matches(
                tournaments.filter(status=TournamentStatus.FINISHED, tournament_type=TournamentType.TOURNAMENT),
                self.request.user,
            ),
            4, "past_tournaments_page", "past-tournaments",
        )
        ctx["open_tournaments_page"] = open_tournaments_page
        ctx["open_tournaments"] = open_tournaments_page.object_list
        ctx["past_tournaments_page"] = past_tournaments_page
        ctx["past_tournaments"] = past_tournaments_page.object_list
        ctx["my_current_tournaments"] = []
        ctx["my_past_tournaments"] = []

        # Sezione 3: duelli aperti (tipo DUEL, iscrizioni aperte)
        open_duels_page = paginate_section(
            self.request,
            Tournament.objects.filter(
                status=TournamentStatus.OPEN, tournament_type=TournamentType.DUEL
            ).select_related("created_by"),
            4, "open_duels_page", "open-duels",
        )
        ctx["open_duels_page"] = open_duels_page
        ctx["open_duels"] = open_duels_page.object_list
        ctx["my_duels"] = []

        # Sezioni personali (solo se autenticato)
        if self.request.user.is_authenticated:
            user_tournaments = tournaments.filter(
                registrations__user=self.request.user, tournament_type=TournamentType.TOURNAMENT
            ).distinct()

            my_current_tournaments_page = paginate_section(
                self.request,
                attach_user_matches(
                    user_tournaments.exclude(status=TournamentStatus.FINISHED),
                    self.request.user,
                ),
                4, "my_current_tournaments_page", "my-current-tournaments",
            )
            my_past_tournaments_page = paginate_section(
                self.request,
                attach_user_matches(
                    user_tournaments.filter(status=TournamentStatus.FINISHED),
                    self.request.user,
                ),
                4, "my_past_tournaments_page", "my-past-tournaments",
            )
            my_duels_page = paginate_section(
                self.request,
                Tournament.objects.filter(
                    tournament_type=TournamentType.DUEL,
                    registrations__user=self.request.user,
                ).distinct().select_related("created_by", "winner"),
                4, "my_duels_page", "my-duels",
            )
            ctx["my_current_tournaments_page"] = my_current_tournaments_page
            ctx["my_current_tournaments"] = my_current_tournaments_page.object_list
            ctx["my_past_tournaments_page"] = my_past_tournaments_page
            ctx["my_past_tournaments"] = my_past_tournaments_page.object_list
            ctx["my_duels_page"] = my_duels_page
            ctx["my_duels"] = my_duels_page.object_list
        return ctx


class TournamentDetailView(DetailView):
    """Dettaglio di un torneo/duello: partecipanti, iscrizione, match.
    Per i duelli reindirizza direttamente al match se esiste."""

    model = Tournament
    template_name = "tournaments/tournament_detail.html"
    context_object_name = "tournament"

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        # I duelli hanno un solo match — reindirizza direttamente lì
        if self.object.is_duel:
            match = self.object.matches.first()
            if match:
                return redirect("tournaments:tournament_match_detail", pk=match.pk)
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return Tournament.objects.prefetch_related(
            "registrations__user",
            "matches__player1__user",
            "matches__player2__user",
            "matches__winner__user",
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tournament = self.object
        registration = None
        if self.request.user.is_authenticated:
            registration = tournament.registrations.filter(user=self.request.user).first()
        participants_qs = tournament.registrations.select_related("user").order_by("created_at")
        participants_page = paginate_section(self.request, participants_qs, 8, "participants_page", "participants")
        latest_round = tournament.matches.order_by("-round_number").values_list("round_number", flat=True).first()
        ctx["registration"] = registration
        ctx["participants"] = participants_page.object_list
        ctx["participants_page"] = participants_page
        ctx["latest_round"] = latest_round
        ctx["latest_matches"] = (
            tournament.matches.filter(round_number=latest_round)
            .select_related("player1", "player2", "winner")
            .order_by("match_number")
            if latest_round
            else []
        )
        ctx["match_count"] = tournament.matches.count()
        ctx["can_register"] = self.request.user.is_authenticated and tournament.can_register and registration is None
        ctx["can_edit_registration"] = (
            self.request.user.is_authenticated
            and registration is not None
            and tournament.status == TournamentStatus.OPEN
        )
        if ctx["can_edit_registration"]:
            ctx["my_decklists"] = build_decklists(registration.deck_codes())
        ctx["user_current_match"] = user_current_tournament_match(self.request.user, tournament)
        ctx["registration_form"] = TournamentRegistrationForm()
        if tournament.is_duel:
            ctx["join_form"] = DuelJoinForm()
        return ctx


class TournamentBracketView(DetailView):
    model = Tournament
    template_name = "tournaments/tournament_bracket.html"
    context_object_name = "tournament"

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        # Tornei aperti non hanno bracket — reindirizza al dettaglio
        if self.object.status == TournamentStatus.OPEN:
            return redirect("tournaments:tournament_detail", pk=self.object.pk)
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return Tournament.objects.prefetch_related(
            "registrations__user",
            "matches__player1__user",
            "matches__player2__user",
            "matches__winner__user",
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        sections = bracket_round_sections(self.object)
        ctx["round_sections"] = sections
        ctx["round_count"] = len(sections)
        ctx["match_count"] = self.object.matches.count()
        ctx["current_round"] = None
        for section in sections:
            if any(match.status != MatchStatus.DONE for match in section["matches"]):
                ctx["current_round"] = section["round"]
                break
        return ctx


def tournament_register(request, pk):
    tournament = get_object_or_404(Tournament, pk=pk)
    if not request.user.is_authenticated:
        return redirect("home:login")

    registration = tournament.registrations.filter(user=request.user).first()
    if tournament.status != TournamentStatus.OPEN:
        messages.error(request, "Le liste non possono più essere modificate: il torneo non è aperto alle iscrizioni.")
        return redirect("tournaments:tournament_detail", pk=tournament.pk)
    if registration is None and not tournament.can_register:
        messages.error(request, "Le iscrizioni per questo torneo non sono aperte.")
        return redirect("tournaments:tournament_detail", pk=tournament.pk)

    if request.method == "POST":
        form = TournamentRegistrationForm(request.POST)
        if form.is_valid():
            is_new_registration = registration is None
            if registration is None:
                registration = TournamentRegistration(tournament=tournament, user=request.user)
            registration.battle_tag = form.cleaned_data["battle_tag"]
            registration.deck_code_1 = form.cleaned_data["deck_code_1"]
            registration.deck_code_2 = form.cleaned_data["deck_code_2"]
            registration.deck_code_3 = form.cleaned_data["deck_code_3"]
            registration.save()
            messages.success(request, "Iscrizione completata." if is_new_registration else "Liste torneo salvate.")
            return redirect("tournaments:tournament_detail", pk=tournament.pk)
        messages.error(request, "Controlla BattleTag e deck code.")
    else:
        initial = {}
        if registration is not None:
            initial = {
                "battle_tag": registration.battle_tag,
                "deck_code_1": registration.deck_code_1,
                "deck_code_2": registration.deck_code_2,
                "deck_code_3": registration.deck_code_3,
            }
        form = TournamentRegistrationForm(initial=initial)

    return render(
        request,
        "tournaments/tournament_register.html",
        {"tournament": tournament, "form": form, "is_editing": registration is not None},
    )


class TournamentMatchDetailView(LoginRequiredMixin, DetailView):
    """Pagina di un match: chat, score, ban."""

    model = TournamentMatch
    template_name = "tournaments/tournament_match_detail.html"
    context_object_name = "match"

    def get_queryset(self):
        return TournamentMatch.objects.select_related(
            "tournament",
            "player1__user",
            "player2__user",
            "winner__user",
        ).prefetch_related("messages__author")

    def get_object(self, queryset=None):
        match = super().get_object(queryset)
        if not user_can_access_match(self.request.user, match):
            raise PermissionDenied
        return match

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        match = self.object
        ctx["message_form"] = TournamentMessageForm()
        ctx["score_form"] = MatchScoreForm(
            initial={"player1_score": match.player1_score, "player2_score": match.player2_score}
        )
        ctx["ban_form"] = DeckBanForm()
        # Decklist dei due giocatori
        ctx["player1_decks"] = build_decklists(match.player1.deck_codes()) if match.player1 else []
        ctx["player2_decks"] = build_decklists(match.player2.deck_codes()) if match.player2 else []
        ctx["user_side"] = user_match_side(self.request.user, match)
        ctx["can_manage_match"] = user_can_manage_match(self.request.user, match)
        # La chat è visibile solo a chi può gestire il match
        ctx["can_view_match_chat"] = ctx["can_manage_match"]
        messages_page = None
        if ctx["can_view_match_chat"]:
            messages_page = paginate_section(
                self.request,
                match.messages.select_related("author").all(),
                8,
                "chat_page",
                "match-chat",
            )
        ctx["messages_page"] = messages_page
        ctx["messages_list"] = messages_page.object_list if messages_page else []
        ctx["both_bans_complete"] = match_bans_complete(match)
        ctx["wait_for_bans"] = match.is_playable and not ctx["both_bans_complete"] and not match.winner_id
        ctx["user_has_submitted_ban"] = match_user_has_submitted_ban(self.request.user, match)
        ctx["can_submit_ban"] = (
            ctx["can_manage_match"]
            and match.is_playable
            and not ctx["both_bans_complete"]
            and not ctx["user_has_submitted_ban"]
        )
        ctx["display_player1_banned_deck"] = match.player1_banned_deck if ctx["both_bans_complete"] else None
        ctx["display_player2_banned_deck"] = match.player2_banned_deck if ctx["both_bans_complete"] else None
        return ctx


@login_required
def tournament_match_score(request, pk):
    match = get_object_or_404(
        TournamentMatch.objects.select_related("player1__user", "player2__user", "tournament"),
        pk=pk,
    )
    if not user_can_manage_match(request.user, match):
        raise PermissionDenied
    if request.method == "POST":
        form = MatchScoreForm(request.POST)
        if form.is_valid():
            update_tournament_match_result(
                match,
                form.cleaned_data["player1_score"],
                form.cleaned_data["player2_score"],
                request.user,
            )
            messages.success(request, "Risultato aggiornato.")
        else:
            messages.error(request, "Score non valido.")
    return redirect("tournaments:tournament_match_detail", pk=match.pk)


@login_required
def tournament_match_ban(request, pk):
    match = get_object_or_404(TournamentMatch.objects.select_related("player1__user", "player2__user"), pk=pk)
    if not user_can_manage_match(request.user, match):
        raise PermissionDenied
    if request.method == "POST":
        form = DeckBanForm(request.POST)
        if form.is_valid():
            success, message = save_match_ban(
                match,
                request.user,
                int(form.cleaned_data["banned_deck"]),
                request.POST.get("target", ""),
            )
            (messages.success if success else messages.error)(request, message)
        else:
            messages.error(request, "Ban non valido.")
    return redirect("tournaments:tournament_match_detail", pk=match.pk)


@login_required
def tournament_match_message(request, pk):
    match = get_object_or_404(TournamentMatch.objects.select_related("player1__user", "player2__user"), pk=pk)
    if not user_can_manage_match(request.user, match):
        raise PermissionDenied
    if request.method == "POST":
        form = TournamentMessageForm(request.POST, request.FILES)
        if form.is_valid():
            save_message(form, request.user, match=match)
        else:
            messages.error(request, "Messaggio non valido.")
    return redirect("tournaments:tournament_match_detail", pk=match.pk)


# ==== DUEL VIEWS ====

def duel_create(request):
    """Crea un duello (torneo con tournament_type=DUEL e max_players=2)."""
    if not request.user.is_authenticated:
        return redirect("home:login")
    if request.method == "POST":
        form = DuelCreateForm(request.POST)
        if form.is_valid():
            tournament = Tournament.objects.create(
                title=form.cleaned_data["title"],
                description=form.cleaned_data.get("description", ""),
                created_by=request.user,
                tournament_type=TournamentType.DUEL,
                max_players=2,
                best_of=3,
            )
            TournamentRegistration.objects.create(
                tournament=tournament,
                user=request.user,
                battle_tag=form.cleaned_data["battle_tag"],
                deck_code_1=form.cleaned_data["deck_code_1"],
                deck_code_2=form.cleaned_data["deck_code_2"],
                deck_code_3=form.cleaned_data["deck_code_3"],
            )
            messages.success(request, "Sfida pubblicata.")
            return redirect("tournaments:tournament_detail", pk=tournament.pk)
    else:
        form = DuelCreateForm()
    return render(request, "tournaments/duel_form.html", {"form": form})


@login_required
def tournament_join(request, pk):
    tournament = get_object_or_404(Tournament, pk=pk, tournament_type=TournamentType.DUEL)
    if not tournament.can_register:
        messages.error(request, "Sfida non disponibile.")
        return redirect("tournaments:tournament_detail", pk=pk)
    if tournament.registrations.filter(user=request.user).exists():
        messages.error(request, "Sei già iscritto.")
        return redirect("tournaments:tournament_detail", pk=pk)

    if request.method == "POST":
        form = DuelJoinForm(request.POST)
        if form.is_valid():
            TournamentRegistration.objects.create(
                tournament=tournament,
                user=request.user,
                battle_tag=form.cleaned_data["battle_tag"],
                deck_code_1=form.cleaned_data["deck_code_1"],
                deck_code_2=form.cleaned_data["deck_code_2"],
                deck_code_3=form.cleaned_data["deck_code_3"],
            )
            if tournament.registrations.count() >= 2:
                tournament.status = TournamentStatus.ONGOING
                tournament.save(update_fields=["status"])
                regs = list(tournament.registrations.order_by("created_at"))
                TournamentMatch.objects.create(
                    tournament=tournament,
                    round_number=1,
                    match_number=1,
                    player1=regs[0],
                    player2=regs[1],
                )
            messages.success(request, "Sei entrato nella sfida. Il match è stato creato.")
        else:
            messages.error(request, "Controlla BattleTag e deck code.")
    return redirect("tournaments:tournament_detail", pk=pk)


@login_required
def tournament_winner(request, pk):
    tournament = get_object_or_404(Tournament, pk=pk, tournament_type=TournamentType.DUEL)
    if not tournament.registrations.filter(user=request.user).exists():
        raise PermissionDenied
    if tournament.status != TournamentStatus.ONGOING:
        raise PermissionDenied

    if request.method == "POST":
        form = TournamentWinnerForm(request.POST, tournament=tournament)
        if form.is_valid():
            winner_id = int(form.cleaned_data["winner"])
            tournament.winner_id = winner_id
            tournament.status = TournamentStatus.FINISHED
            tournament.save(update_fields=["winner", "status"])
            messages.success(request, "Vincitore salvato.")
        else:
            messages.error(request, "Selezione non valida.")
    return redirect("tournaments:tournament_detail", pk=pk)
