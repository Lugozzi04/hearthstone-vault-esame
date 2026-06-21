# Vista per la tier list competitiva.
# Mostra tutti i MetaTierEntry attivi, raggruppati per tier (S→D)
# e ordinati per sort_order all'interno di ogni tier.
# Solo le entry con is_active=True vengono mostrate.

from django.core.paginator import Paginator
from django.views.generic import ListView

from .models import MetaTierEntry

TIER_ORDER = {"S": 0, "A": 1, "B": 2, "C": 3, "D": 4}
PER_PAGE = 20


class MetaTierListView(ListView):
    """Tier list S→D. Mostra solo le entry attive, raggruppate per tier."""

    model = MetaTierEntry
    template_name = "meta/meta_tier_list.html"
    context_object_name = "entries"

    def get_queryset(self):
        return (
            MetaTierEntry.objects.filter(is_active=True)
            .select_related("deck", "deck__owner")
            .order_by("tier", "sort_order", "title")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        entries = context["entries"]
        tier_sections = []
        for tier_code in ["S", "A", "B", "C", "D"]:
            tier_entries = [e for e in entries if e.tier == tier_code]
            if not tier_entries:
                continue
            # Una pagina sola per tier (max 50 entry per tier, non serve paginazione)
            paginator = Paginator(tier_entries, 50)
            page_obj = paginator.get_page(1)
            tier_sections.append({
                "code": tier_code,
                "label": tier_entries[0].get_tier_display(),
                "count": len(tier_entries),
                "entries": page_obj.object_list,
                "page_obj": page_obj,
            })
        context["tier_sections"] = tier_sections
        return context
