"""Zugeklappte Abschnitte einer Detailseite (z.B. Parallelgruppen) öffnen.

HISinOne merkt sich je Nutzer, welche Abschnitte zu sind, und liefert deren
Inhalt dann gar nicht mit - erst der Knopf im Titel lädt ihn per Ajax nach.
Öffnen ändert nur diesen gemerkten Anzeige-Zustand.
"""

import re
from urllib.parse import urljoin

import requests

from .jsf import AjaxForm, JsfConnection, find_form, jsf_updates

COLLAPSED_PANEL = re.compile(
    r'<div\b[^>]*\bid="([^"]*):collapsiblePanel"[^>]*>\s*<input\b[^>]*>\s*'
    r'<div class="collapsedTitle\b'
)
DIV_TAG = re.compile(r"<(/?)div\b", re.I)


def collapsed_panels(html: str) -> list[str]:
    """Ids der zugeklappten Abschnitte (= der Bereiche, die der Knopf neu rendert)."""
    return list(dict.fromkeys(COLLAPSED_PANEL.findall(html)))


def open_panels(session: requests.Session, page_url: str, html: str, timeout: int) -> str:
    """HTML mit allen Abschnitten geöffnet; ein Request je Abschnitt.
    html muss frisch sein (gültiger ViewState)."""
    for panel in collapsed_panels(html):
        html = _open_panel(session, page_url, html, panel, timeout)
    return html


def _open_panel(
    session: requests.Session, page_url: str, html: str, panel: str, timeout: int
) -> str:
    form_id = panel.split(":")[0]  # JSF-ids beginnen mit der Formular-id
    action, form_html = find_form(html, form_id)
    connection = JsfConnection(session, page_url, timeout)
    form = AjaxForm(connection, urljoin(page_url, action), form_html)
    updates = jsf_updates(form, f"{panel}:minmax")
    fragment = updates.get(panel)
    return replace_div(html, panel, fragment) if fragment else html


def div_span(html: str, element_id: str) -> tuple[int, int] | None:
    """Anfang und Ende (hinter dem </div>) des <div> mit dieser id samt Inhalt."""
    start = re.search(rf'<div\b[^>]*\bid="{re.escape(element_id)}"', html)
    if not start:
        return None
    depth = 0
    for tag in DIV_TAG.finditer(html, start.start()):
        depth += -1 if tag.group(1) else 1
        if depth == 0:
            return start.start(), html.find(">", tag.end()) + 1
    return None


def replace_div(html: str, element_id: str, new_html: str) -> str:
    """Ersetzt das <div> mit dieser id samt Inhalt (bis zum passenden </div>)."""
    span = div_span(html, element_id)
    if not span:
        return html
    return html[: span[0]] + new_html + html[span[1] :]
