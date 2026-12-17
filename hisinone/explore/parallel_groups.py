"""Parallelgruppen einer Veranstaltung aus ihrer Detailseite: je Abschnitt
``parallelGroupSchedule_N`` der Name, die regelmäßigen Termine, die Anzahl
Plätze und die Zahl der Zugelassenen.

Die Beschriftungen sind die der deutschen Oberfläche (wie die übrigen Parser).
Die Abschnitte müssen geöffnet sein (siehe collapsed_panels).
"""

import re
from dataclasses import dataclass, field

from .collapsed_panels import div_span
from .detail_tables import CELL, INNER_TABLE, ROW, SORT_HINT
from .html_text import text_of

PANEL = re.compile(r'<div\b[^>]*\bid="([^"]*:parallelGroupSchedule_\d+:collapsiblePanel)"')
TITLE = re.compile(r"<h3\b[^>]*>(.*?)</h3>", re.S)
CAPACITY_LABEL = "Maximale Anzahl Teilnehmer/-innen"
ADMITTED_LABEL = "zugelassen"
RHYTHM, WEEKDAY, CLOCK, PERIOD = "Rhythmus", "Wochentag", "Von - Bis", "Startdatum - Enddatum"
WEEKLY = "wöchentlich"
ONE_OFF = "Einzeltermin"  # einzelne Termine/Ausnahmen gehören nicht zum Stundenplan-Muster


@dataclass
class ParallelGroup:
    """Eine Parallelgruppe; Zahlen als Text ("" = nicht angegeben)."""

    name: str
    slots: list[str] = field(default_factory=list)  # regelmäßige Termine, lesbar
    capacity: str = ""
    admitted: str = ""


def parse_parallel_groups(html: str) -> list[ParallelGroup]:
    """Alle Parallelgruppen der Seite in Seitenreihenfolge."""
    groups = []
    for panel_id in dict.fromkeys(PANEL.findall(html)):
        span = div_span(html, panel_id)
        if span:
            groups.append(_group(html[span[0] : span[1]]))
    return groups


def _group(panel: str) -> ParallelGroup:
    title = TITLE.search(panel)
    return ParallelGroup(
        name=text_of(title.group(1)) if title else "",
        slots=regular_slots(panel),
        capacity=_answer(panel, CAPACITY_LABEL),
        admitted=_answer(panel, ADMITTED_LABEL),
    )


def _answer(panel: str, label: str) -> str:
    """Wert hinter der Beschriftung ("zugelassen: " -> "13")."""
    pattern = (rf"{re.escape(label)}\s*:?\s*</(?:label|div)>\s*"
               r'<div\b[^>]*class="answer[^"]*"[^>]*>(.*?)</div>')  # fmt: skip
    match = re.search(pattern, panel, re.S)
    return text_of(match.group(1)) if match else ""


def regular_slots(panel: str) -> list[str]:
    """Zeilen der Terminetabelle ohne Einzeltermine, als "Mi 10:15–13:30"."""
    rows = [_texts(row) for row in ROW.findall(_appointment_table(panel))]
    if len(rows) < 2:
        return []
    header = [SORT_HINT.sub("", name) for name in rows[0]]
    entries = [dict(zip(header, cells, strict=False)) for cells in rows[1:]]
    return [slot_text(entry) for entry in entries if entry.get(RHYTHM) != ONE_OFF]


def _appointment_table(panel: str) -> str:
    """Die Terminetabelle (Kopf "Rhythmus"). Eine Bemerkung kann selbst Tabellen
    enthalten; die innersten ohne diesen Kopf fallen nach und nach weg."""
    while tables := INNER_TABLE.findall(panel):
        found = next((table for table in tables if RHYTHM in table), "")
        if found:
            return found
        for table in tables:
            panel = panel.replace(table, "")
    return ""


def _texts(row: str) -> list[str]:
    return [text_of(content) for _, content in CELL.findall(row)]


def slot_text(entry: dict[str, str]) -> str:
    """ "Mi 10:15–13:30"; was vom Wochenmuster abweicht (Rhythmus, Zeitraum bei
    Terminen ohne Wochentag) steht in Klammern."""
    clock = entry.get(CLOCK, "").replace(" - ", "–")
    head = " ".join(part for part in (entry.get(WEEKDAY, ""), clock) if part not in ("", "-"))
    rhythm = entry.get(RHYTHM, "")
    details = [rhythm] if rhythm != WEEKLY else []
    if not entry.get(WEEKDAY) and entry.get(PERIOD, "").strip(" -"):
        details.append(entry[PERIOD])
    if not head:
        return ", ".join(details)
    return f"{head} ({', '.join(details)})" if details else head
