"""JSF-Ajax-Buttons klicken wie jsf.ajax.request im Browser."""

import html as htmlmod
import re
from dataclasses import dataclass
from urllib.parse import urljoin

import requests

from hisinone.noten import HISinOneError

from .html_text import attribute
from .pacer import pacer

AJAX_HEADERS = {"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"}
SELECT = re.compile(r'<select\b[^>]*\bname="([^"]*)"[^>]*>(.*?)</select>', re.S)
OPTION = re.compile(r"<option\b[^>]*>")


@dataclass(frozen=True)
class JsfConnection:
    """Womit und von welcher Seite aus geklickt wird."""

    session: requests.Session
    page_url: str
    timeout: int


@dataclass(frozen=True)
class AjaxForm:
    """Formular, an das ein Ajax-Request geht (html = inneres HTML)."""

    connection: JsfConnection
    post_url: str
    html: str


def find_form(html: str, form_id: str) -> tuple[str, str]:
    """(action, inneres HTML) des Formulars mit dieser id."""
    pattern = rf'<form\b[^>]*\bid="{re.escape(form_id)}"[^>]*>(.*?)</form>'
    match = re.search(pattern, html, re.S)
    if not match:
        raise HISinOneError(f"Formular {form_id} nicht gefunden.")
    open_tag = match.group(0)[: match.group(0).find(">") + 1]
    return attribute(open_tag, "action"), match.group(1)


def hidden_fields(form_html: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for tag in re.findall(r'<input\b[^>]*type="hidden"[^>]*>', form_html):
        if name := attribute(tag, "name"):
            fields.setdefault(name, attribute(tag, "value"))
    return fields


def selected_options(form_html: str) -> dict[str, str]:
    """Gewählter Wert jeder Auswahlliste (z.B. Semester auf Veranstaltungsseiten);
    ohne sie verwirft der Server ein abgeschicktes Formular und startet neu."""
    fields: dict[str, str] = {}
    for name, options in SELECT.findall(form_html):
        selected = [tag for tag in OPTION.findall(options) if " selected" in tag]
        if name and selected:
            fields[name] = attribute(selected[0], "value")
    return fields


def jsf_click(connection: JsfConnection, html: str, form_id: str, button_id: str) -> str:
    """Klickt den Button und liefert das HTML aller aktualisierten Bereiche
    (partial-response)."""
    action, form_html = find_form(html, form_id)
    form = AjaxForm(connection, urljoin(connection.page_url, action), form_html)
    return "\n".join(jsf_updates(form, button_id).values())


def jsf_updates(
    form: AjaxForm, source_id: str, values: dict[str, str] | None = None
) -> dict[str, str]:
    """Klickt Button oder Link im Formular; {id des Bereichs: neues HTML}.
    values: Eingaben im Formular (z.B. gewählte Filter)."""
    return jsf_partial(form, _ajax_fields(form.html, source_id) | (values or {}))


def jsf_partial(form: AjaxForm, fields: dict[str, str]) -> dict[str, str]:
    """Ajax-Request mit den Formularfeldern plus `fields` (z.B. Blättern
    in einer PrimeFaces-Tabelle); {id des Bereichs: neues HTML}."""
    data = hidden_fields(form.html) | fields
    pacer.step()
    connection = form.connection
    response = connection.session.post(
        form.post_url, data=data, timeout=connection.timeout,
        headers=AJAX_HEADERS | {"Referer": connection.page_url},
    )  # fmt: skip
    response.encoding = "utf-8"
    parts = re.findall(r'<update\b[^>]*\bid="([^"]*)"[^>]*><!\[CDATA\[(.*?)\]\]></update>',
                       response.text, re.S)  # fmt: skip
    if not parts:
        source = fields.get("javax.faces.source", "")
        raise HISinOneError(f"Unerwartete Antwort auf {source} (HTTP {response.status_code}).")
    return dict(parts)


def _ajax_fields(form_html: str, source_id: str) -> dict[str, str]:
    """Die Felder, die jsf.ajax.request zum Formular hinzufügt."""
    pattern = rf'<(button|a)\b[^>]*\bid="{re.escape(source_id)}"[^>]*>'
    source = re.search(pattern, form_html)
    if not source:
        raise HISinOneError(f"Button/Link {source_id} nicht gefunden.")
    execute_ids, render_ids = _partial_ids(attribute(source.group(0), "onclick"), source_id)
    # Nur ein Button schickt seinen Wert mit, ein Link nicht
    own_value = (
        {source_id: attribute(source.group(0), "value")} if source.group(1) == "button" else {}
    )
    return own_value | {
        "javax.faces.source": source_id,
        "javax.faces.partial.event": "click",
        "javax.faces.partial.execute": execute_ids,
        "javax.faces.partial.render": render_ids,
        "javax.faces.behavior.event": "action",
        "javax.faces.partial.ajax": "true",
    }


def _partial_ids(onclick: str, source_id: str) -> tuple[str, str]:
    """(execute, render) aus dem onclick von jsf.ajax.request."""
    # Welche Bereiche neu gerendert werden, steht im onclick
    onclick = htmlmod.unescape(onclick)
    render = re.search(r"render:\\?'([^'\\]*)", onclick)
    render_ids = render.group(1) if render else "@form"
    execute = re.search(r"execute:\\?'([^'\\]*)", onclick)
    # Nur feste ids übernehmen (z.B. ein anderes Formular); @this/@form wie bisher
    explicit = execute and "@" not in execute.group(1)
    execute_ids = execute.group(1).strip() if explicit else source_id
    return execute_ids, render_ids.replace("@this", source_id).strip()
