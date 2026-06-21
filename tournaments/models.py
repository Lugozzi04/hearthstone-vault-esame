# Modelli per tornei, duelli, match e chat.
#
# Flusso di un torneo:
#   OPEN (iscrizioni) → ONGOING (bracket generato) → FINISHED (vincitore)
#
# I duelli sono tornei con tournament_type=DUEL e max_players=2.
# Condividono lo stesso modello Tournament ma hanno flusso semplificato:
#   OPEN → secondo giocatore si unisce → ONGOING + match creato → FINISHED
#
# TournamentMatch usa round_number + match_number per indicizzare
# il bracket a eliminazione. La unique constraint su (tournament, round, match)
# impedisce duplicati nello stesso slot del bracket.

from django.conf import settings
from django.db import models


class TournamentType(models.TextChoices):
    TOURNAMENT = "TOURNAMENT", "Torneo"
    DUEL = "DUEL", "Duello"


class TournamentStatus(models.TextChoices):
    OPEN = "OPEN", "Iscrizioni aperte"
    ONGOING = "ONGOING", "In corso"
    FINISHED = "FINISHED", "Concluso"


class MatchStatus(models.TextChoices):
    PENDING = "PENDING", "Da giocare"
    REPORTED = "REPORTED", "Risultato segnalato"
    DONE = "DONE", "Concluso"


class Tournament(models.Model):
    """Torneo o duello. La distinzione è data da tournament_type.
    - TOURNAMENT: bracket a eliminazione, max_players multiplo di 2
    - DUEL: 1v1, max_players=2, un solo match"""

    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    prize_pool = models.CharField(max_length=160, blank=True)
    scheduled_at = models.DateTimeField(blank=True, null=True)
    status = models.CharField(
        max_length=16,
        choices=TournamentStatus.choices,
        default=TournamentStatus.OPEN,
        db_index=True,
    )
    tournament_type = models.CharField(
        max_length=16,
        choices=TournamentType.choices,
        default=TournamentType.TOURNAMENT,
    )
    max_players = models.PositiveSmallIntegerField(default=8)
    best_of = models.PositiveSmallIntegerField(default=3)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,   # mantiene il torneo anche se l'utente viene eliminato
        related_name="created_tournaments",
        blank=True, null=True,
    )
    winner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="won_duels",
        blank=True, null=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mazzi_tournament'
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def can_register(self):
        """Iscrizioni possibili solo se OPEN e con posti liberi."""
        return self.status == TournamentStatus.OPEN and self.registrations.count() < self.max_players

    @property
    def is_duel(self):
        return self.tournament_type == TournamentType.DUEL

    def save(self, *args, **kwargs):
        was_open = self.pk is None or Tournament.objects.filter(
            pk=self.pk, status=TournamentStatus.OPEN
        ).exists()
        super().save(*args, **kwargs)
        # Genera il bracket automaticamente quando il torneo passa da OPEN a ONGOING
        if was_open and self.status == TournamentStatus.ONGOING and not self.is_duel:
            self.refresh_from_db()
            if not self.matches.exists():
                from .services import build_initial_bracket
                try:
                    build_initial_bracket(self)
                except Exception:
                    pass  # Se fallisce, lo staff può riprovare dal DB


class TournamentRegistration(models.Model):
    """Iscrizione di un utente a un torneo.
    Ogni utente può iscriversi una sola volta per torneo (UniqueConstraint).
    Fino a 3 deck code: deck_code_1 obbligatorio, 2 e 3 opzionali."""

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="registrations")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tournament_registrations",
    )
    battle_tag = models.CharField(max_length=80)
    deck_code_1 = models.TextField()
    deck_code_2 = models.TextField(blank=True)
    deck_code_3 = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'mazzi_tournamentregistration'
        constraints = [
            # Un utente non può iscriversi due volte allo stesso torneo
            models.UniqueConstraint(fields=["tournament", "user"], name="unique_user_per_tournament")
        ]
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.battle_tag} - {self.tournament.title}"

    def deck_codes(self):
        """Restituisce la lista dei deck code non vuoti (1-3 elementi)."""
        return [c for c in [self.deck_code_1, self.deck_code_2, self.deck_code_3] if c]


class TournamentMatch(models.Model):
    """Singolo match nel bracket di un torneo.
    Indicizzato da round_number (1=primo turno, 2=quarti, 3=semi, 4=finale)
    e match_number (posizione nel round).
    I ban (player1_banned_deck, player2_banned_deck) sono indici
    (1, 2 o 3) che puntano ai deck code della registrazione."""

    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name="matches")
    round_number = models.PositiveSmallIntegerField(default=1, db_index=True)
    match_number = models.PositiveSmallIntegerField(default=1, db_index=True)
    player1 = models.ForeignKey(
        TournamentRegistration,
        on_delete=models.SET_NULL,   # mantiene il match se la registrazione viene eliminata
        related_name="matches_as_player1",
        blank=True, null=True,
    )
    player2 = models.ForeignKey(
        TournamentRegistration,
        on_delete=models.SET_NULL,
        related_name="matches_as_player2",
        blank=True, null=True,
    )
    player1_score = models.PositiveSmallIntegerField(default=0)
    player2_score = models.PositiveSmallIntegerField(default=0)
    # Ban: intero 1-3 che indica quale deck dell'avversario viene bannato
    player1_banned_deck = models.PositiveSmallIntegerField(blank=True, null=True)
    player2_banned_deck = models.PositiveSmallIntegerField(blank=True, null=True)
    status = models.CharField(
        max_length=16,
        choices=MatchStatus.choices,
        default=MatchStatus.PENDING,
        db_index=True,
    )
    winner = models.ForeignKey(
        TournamentRegistration,
        on_delete=models.SET_NULL,
        related_name="won_matches",
        blank=True, null=True,
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reported_tournament_matches",
        blank=True, null=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'mazzi_tournamentmatch'
        constraints = [
            # Non possono esistere due match nello stesso slot del bracket
            models.UniqueConstraint(
                fields=["tournament", "round_number", "match_number"],
                name="unique_match_per_tournament_round",
            )
        ]
        ordering = ["tournament", "round_number", "match_number"]

    def __str__(self):
        return f"{self.tournament.title} - R{self.round_number} M{self.match_number}"

    @property
    def is_playable(self):
        """Il match è giocabile solo se entrambi i giocatori sono assegnati."""
        return self.player1_id is not None and self.player2_id is not None


class TournamentMessage(models.Model):
    """Messaggio nella chat di un match o torneo.
    Può essere collegato a un match (chat di segnalazione)
    o direttamente al torneo (chat generale)."""

    tournament = models.ForeignKey(
        Tournament,
        on_delete=models.CASCADE,
        related_name="tournament_messages",
        blank=True, null=True,
    )
    match = models.ForeignKey(
        TournamentMatch,
        on_delete=models.CASCADE,
        related_name="messages",
        blank=True, null=True,
    )
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.TextField(blank=True)
    image = models.ImageField(upload_to="tournament_messages/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'mazzi_tournamentmessage'
        ordering = ["created_at"]

    def __str__(self):
        return f"Messaggio {self.match_id or self.tournament_id} di {self.author.username}"
