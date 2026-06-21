# Vista per il profilo utente.
# Se l'utente visita il proprio profilo, può modificare bio e avatar.
# Se visita il profilo di un altro utente, vede solo i dati pubblici.
# L'utente loggato accede al proprio profilo senza specificare un ID
# (request.user viene usato automaticamente).

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from decks.models import Deck, DeckComment, DeckLike
from home.pagination import paginate_section

from .forms import UserProfileForm
from .models import UserProfile

User = get_user_model()


@login_required
def profile_view(request):
    """Profilo dell'utente loggato: visualizza e modifica bio e avatar."""
    profile_user = request.user
    profile, _ = UserProfile.objects.get_or_create(user=profile_user)

    if request.method == "POST":
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profilo aggiornato.")
            return redirect("profiles:profile")
    else:
        form = UserProfileForm(instance=profile)

    decks_qs = (
        Deck.objects.filter(owner=profile_user)
        .select_related("owner")
        .order_by("-updated_at")
    )
    comments_qs = (
        DeckComment.objects.filter(author=profile_user)
        .select_related("deck")
        .order_by("-created_at")
    )
    likes_qs = (
        DeckLike.objects.filter(user=profile_user)
        .select_related("deck")
        .order_by("-created_at")
    )

    context = {
        "profile": profile,
        "profile_user": profile_user,
        "can_edit_profile": True,
        "profile_form": form,
        "deck_count": decks_qs.count(),
        "comment_count": comments_qs.count(),
        "like_count": likes_qs.count(),
        "profile_decks": decks_qs[:20],
        "profile_comments": comments_qs[:20],
        "profile_likes": likes_qs[:20],
    }

    return render(request, "profiles/profile.html", context)


def public_profile_view(request, username):
    """Profilo pubblico di un utente. Visibile da chiunque."""
    profile_user = get_object_or_404(User, username=username)
    profile = get_object_or_404(UserProfile, user=profile_user)

    decks_qs = (
        Deck.objects.filter(owner=profile_user)
        .select_related("owner")
        .order_by("-updated_at")
    )
    comments_qs = (
        DeckComment.objects.filter(author=profile_user)
        .select_related("deck")
        .order_by("-created_at")
    )
    likes_qs = (
        DeckLike.objects.filter(user=profile_user)
        .select_related("deck")
        .order_by("-created_at")
    )

    context = {
        "profile": profile,
        "profile_user": profile_user,
        "can_edit_profile": request.user == profile_user,
        "profile_form": None,
        "deck_count": decks_qs.count(),
        "comment_count": comments_qs.count(),
        "like_count": likes_qs.count(),
        "profile_decks": decks_qs[:20],
        "profile_comments": comments_qs[:20],
        "profile_likes": likes_qs[:20],
    }

    return render(request, "profiles/profile.html", context)
