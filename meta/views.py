# Vista per la tier list competitiva.
# Mostra tutti i MetaTierEntry attivi, raggruppati per tier (S→D)
# e ordinati per sort_order all'interno di ogni tier.
# Solo le entry con is_active=True vengono mostrate.

from django.views.generic import ListView

from home.pagination import paginate_section

from .models import MetaTierEntry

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
        tier_sections = []
        for tier_code in ["S", "A", "B", "C", "D"]:
            tier_entries = self.get_queryset().filter(tier=tier_code)
            if not tier_entries.exists():
                continue
            page_obj = paginate_section(
                self.request,
                tier_entries,
                PER_PAGE,
                f"tier_{tier_code}_page",
                f"tier-{tier_code.lower()}",
            )
            tier_sections.append({
                "code": tier_code,
                "label": tier_entries.first().get_tier_display(),
                "count": tier_entries.count(),
                "entries": page_obj.object_list,
                "page_obj": page_obj,
            })
        context["tier_sections"] = tier_sections
        return context
