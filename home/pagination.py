# Utility di paginazione per sezioni multiple nella stessa pagina.
# Invece di usare il paginatore standard di Django (che gestisce
# una sola lista per pagina), paginate_section() permette di avere
# fino a 6 sezioni paginate indipendentemente nella stessa view
# (es. tornei aperti, tornei passati, duelli... nella TournamentListView).
#
# Ogni sezione ha il suo page_param (es. "open_tournaments_page")
# e un anchor HTML per lo scroll al contenuto giusto dopo il cambio pagina.

from django.core.paginator import Paginator


def paginate_section(request, items, per_page, page_param, anchor=None):
    """Pagina una lista per una sezione specifica della pagina.
    Restituisce un Page object con page_param, base_query e anchor
    per costruire i link di navigazione nel template."""
    paginator = Paginator(items, per_page)
    page_obj = paginator.get_page(request.GET.get(page_param))
    # Rimuove il page_param dalla query string base per non duplicarlo
    base_query = request.GET.copy()
    base_query.pop(page_param, None)
    page_obj.page_param = page_param
    page_obj.base_query = base_query.urlencode()
    page_obj.anchor = anchor or page_param
    return page_obj
