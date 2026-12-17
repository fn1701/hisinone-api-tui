"""Parallelgruppen als Zeilen unter einer Veranstaltung im Studienplaner.

Der Planer-Baum kennt nur Infofelder nach Position ("1", "2", ...); die
Gruppenzeilen belegen die ersten beiden davon. Die Werte nennen sich selbst
("13 von 16 zugelassen"), damit sie unter jeder Überschrift lesbar bleiben,
und bleiben wenige, damit alles ohne seitliches Blättern sichtbar ist.
"""

from .parallel_groups import ParallelGroup
from .table_model import Row, TreeTable

GROUP_TYPE = "Parallelgruppe"
HOLDER_TYPES = {"Veranstaltung", "VeranstaltungPlanelement"}  # Zeilen mit Gruppen darunter
NO_SLOTS = "keine regelmäßigen Termine"


def can_have_groups(row: Row) -> bool:
    """Veranstaltung bzw. ihre Termine-Zeile mit eigener Detailseite."""
    return bool(row.get("url")) and row.get("typ") in HOLDER_TYPES


def group_rows(groups: list[ParallelGroup], depth: int) -> list[Row]:
    """Eine Zeile je Gruppe in der Tiefe depth."""
    return [_row(group, depth) for group in groups]


def _row(group: ParallelGroup, depth: int) -> Row:
    return {
        "tiefe": depth,
        "Titel": group.name,
        "1": "; ".join(group.slots) or NO_SLOTS,
        "2": _admission(group),
        "typ": GROUP_TYPE,
        "url": "",
    }


def _admission(group: ParallelGroup) -> str:
    """ "13 von 16 zugelassen"; fehlt eine Zahl, nur die andere.

    Sind noch Plätze frei, steht dahinter "(3 frei)" -- so findet der
    Textfilter (z.B. Regex `\\d+ frei`) Gruppen mit freien Plätzen.
    """
    if group.admitted and group.capacity:
        return f"{group.admitted} von {group.capacity} zugelassen{_free_suffix(group)}"
    if group.admitted:
        return f"{group.admitted} zugelassen"
    return f"{group.capacity} Plätze" if group.capacity else ""


def _free_suffix(group: ParallelGroup) -> str:
    """Der Zusatz "(3 frei)" bei übrigen Plätzen; sonst leer (auch bei unlesbaren Zahlen)."""
    if not (group.admitted.isdigit() and group.capacity.isdigit()):
        return ""
    free = int(group.capacity) - int(group.admitted)
    return f" ({free} frei)" if free > 0 else ""


def remove_group_rows(table: TreeTable, holder: Row) -> None:
    """Die Gruppenzeilen direkt unter holder entfernen (falls geladen)."""
    start = next(pos for pos, row in enumerate(table.rows) if row is holder) + 1
    end = start
    while end < len(table.rows) and table.rows[end].get("typ") == GROUP_TYPE:
        end += 1
    del table.rows[start:end]


def group_holder(table: TreeTable, row: Row) -> Row:
    """Bei einer Gruppenzeile die Zeile darüber, der sie gehört; sonst row."""
    if row.get("typ") != GROUP_TYPE:
        return row
    index = next(pos for pos, other in enumerate(table.rows) if other is row)
    while table.rows[index]["tiefe"] >= row["tiefe"]:
        index -= 1
    return table.rows[index]
