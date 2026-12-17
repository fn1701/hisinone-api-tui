"""Enter auf einer Veranstaltung (bzw. ihrer Termine-Zeile) im Studienplaner:
die Parallelgruppen von der Detailseite holen und als Kinder einfügen. Die
Detailseite kommt aus dem Cache (wie bei g), R holt sie frisch vom Server -
die Zahl der Zugelassenen ändert sich laufend. G macht das für alle sichtbaren
Veranstaltungen auf einmal."""

from urllib.parse import urljoin

from textual import work
from textual.binding import Binding

from hisinone.explore.links import clean_url
from hisinone.explore.parallel_groups import parse_parallel_groups
from hisinone.explore.parallel_rows import (
    can_have_groups,
    group_holder,
    group_rows,
    remove_group_rows,
)
from hisinone.explore.subtree_merge import has_child_rows, merge_subtree
from hisinone.explore.table_model import Row

from .current_page import CurrentPage

GROUP_BINDINGS = [
    Binding("R", "reload_groups", "Gruppen neu laden", show=False),
    Binding("G", "load_all_groups", "Alle Gruppen"),
]


class GroupLoading:
    """Mixin des Tabellen-Screens (nutzt table, _show_unfolded von
    SubtreeLoading sowie app.page, app.store und app._fetch_linked)."""

    def load_groups(self, row: Row, fresh: bool = False) -> None:
        self.notify(f"Lade Parallelgruppen von {row.get(self.table.title_col, '')} ...")
        self._fetch_groups(row, fresh)

    def action_reload_groups(self) -> None:
        """R: Parallelgruppen der Zeile (oder ihrer Gruppe) frisch vom Server."""
        row = self.current_row()
        holder = group_holder(self.table, row) if row else None
        if holder and can_have_groups(holder):
            self.load_groups(holder, fresh=True)
        else:
            self.notify("R: Zeile einer Veranstaltung oder Parallelgruppe wählen.",
                        severity="warning")  # fmt: skip

    def action_load_all_groups(self) -> None:
        """G: Parallelgruppen aller sichtbaren Veranstaltungen ohne Gruppen laden."""
        rows = [row for row in self.shown_rows if self._wants_groups(row)]
        if not rows:
            self.notify("Keine sichtbare Veranstaltung ohne geladene Gruppen.", severity="warning")
            return
        self.notify(f"Lade Parallelgruppen von {len(rows)} Veranstaltungen ...")
        self._fetch_all_groups(rows)

    def _wants_groups(self, row: Row) -> bool:
        """Veranstaltung bzw. Termine-Zeile, deren Gruppen noch fehlen."""
        return (can_have_groups(row) and not row.get("subtree_url")
                and not has_child_rows(self.table, row))  # fmt: skip

    @work(thread=True, exclusive=True, group="groups")
    def _fetch_all_groups(self, rows: list[Row]) -> None:
        """Nacheinander (Pausen macht der Pacer); Gecachtes kommt sofort."""
        loaded = 0
        for row in rows:
            groups = parse_parallel_groups(self._group_page_html(row, False))
            if groups:
                children = group_rows(groups, row["tiefe"] + 1)
                self.app.call_from_thread(self._insert_groups, row, children)
                loaded += 1
        self.app.call_from_thread(
            self.notify, f"Parallelgruppen: {loaded} von {len(rows)} Veranstaltungen"
        )

    def _group_page_html(self, row: Row, fresh: bool) -> str:
        """HTML der Detailseite aus dem Cache bzw. vom Server; "" bei Fehler."""
        page = self._group_page(row, fresh)
        return page.html if page else ""

    def _group_page(self, row: Row, fresh: bool) -> CurrentPage | None:
        url = urljoin(self.app.page.server_url, row["url"])
        cached = None if fresh else self.app.store.get(clean_url(url), "")
        name = str(row.get(self.table.title_col, ""))
        return cached[0] if cached else self.app._fetch_linked(url, name)

    @work(thread=True, exclusive=True, group="subtree")
    def _fetch_groups(self, row: Row, fresh: bool) -> None:
        page = self._group_page(row, fresh)
        groups = parse_parallel_groups(page.html) if page else []
        if groups:
            children = group_rows(groups, row["tiefe"] + 1)
            self.app.call_from_thread(self._insert_groups, row, children)
        elif page:  # z.B. Veranstaltung ohne Gruppen: wie bisher die Seite zeigen
            self.app.call_from_thread(self._open_without_groups, row)

    def _open_without_groups(self, row: Row) -> None:
        self.notify("Keine Parallelgruppen - öffne die Seite.")
        self.app.open_from_table(row["url"], str(row.get(self.table.title_col, "")))

    def _insert_groups(self, row: Row, children: list[Row]) -> None:
        remove_group_rows(self.table, row)  # bei R: die alten Zahlen ersetzen
        merge_subtree(self.table, row, children)
        self.app.store.update_table(self.app.page.stable_url, self.table)
        self._show_unfolded(row)
