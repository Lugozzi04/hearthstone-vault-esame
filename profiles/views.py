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


def build_profile_context(request, profile_user, profile, form=None):
    """Costruisce le tre sezioni paginate condivise dai profili."""
    decks = Deck.objects.filter(owner=profile_user).select_related("owner").order_by("-updated_at")
    comments = DeckComment.objects.filter(author=profile_user).select_related("deck").order_by("-created_at")
    likes = DeckLike.objects.filter(user=profile_user).select_related("deck").order_by("-created_at")

    decks_page = paginate_section(request, decks, 10, "decks_page", "profile-decks")
    comments_page = paginate_section(request, comments, 10, "comments_page", "profile-comments")
    likes_page = paginate_section(request, likes, 10, "likes_page", "profile-likes")

    return {
        "profile": profile,
        "profile_user": profile_user,
        "can_edit_profile": form is not None,
        "profile_form": form,
        "deck_count": decks.count(),
        "comment_count": comments.count(),
        "like_count": likes.count(),
        "profile_decks": decks_page.object_list,
        "profile_comments": comments_page.object_list,
        "profile_likes": likes_page.object_list,
        "profile_decks_page": decks_page,
        "profile_comments_page": comments_page,
        "profile_likes_page": likes_page,
    }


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

    return render(
        request,
        "profiles/profile.html",
        build_profile_context(request, profile_user, profile, form),
    )


def public_profile_view(request, username):
    """Profilo pubblico di un utente. Visibile da chiunque."""
    profile_user = get_object_or_404(User, username=username)
    if request.user.is_authenticated and request.user == profile_user:
        return redirect("profiles:profile")

    profile, _ = UserProfile.objects.get_or_create(user=profile_user)
    return render(
        request,
        "profiles/profile.html",
        build_profile_context(request, profile_user, profile),
    )
