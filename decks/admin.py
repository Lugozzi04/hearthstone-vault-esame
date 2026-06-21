from django.contrib import admin

from .models import Deck, DeckCard, DeckComment, DeckLike

admin.site.register(Deck)
admin.site.register(DeckCard)
admin.site.register(DeckComment)
admin.site.register(DeckLike)
