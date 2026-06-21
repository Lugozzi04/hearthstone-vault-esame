from django.contrib import admin

from .models import Tournament, TournamentMatch, TournamentMessage, TournamentRegistration

admin.site.register(Tournament)
admin.site.register(TournamentMatch)
admin.site.register(TournamentMessage)
admin.site.register(TournamentRegistration)
