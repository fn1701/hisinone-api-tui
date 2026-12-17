# Studienplaner und Detailseiten

## Studienplaner

Der Link „Studienplaner“ öffnet eine eigene Seite: oben Studiengang und die
Filter der Seitenleiste (Semester, Studiensemester, Veranstaltungen,
Prüfungen …), darunter die geladene Tabelle mit allem, was die
[Vollbild-Tabelle](explorer.md#tabellen) kann.

| Taste | Aktion |
| --- | --- |
| `l` / „Übernehmen“ | Auswahl laden (aus dem Cache, falls vorhanden) |
| `r` | Auswahl neu vom Server laden |
| `f` / Klick auf die Titelleiste | Tabelle im Vollbild (ohne Auswahlfelder) |
| `g` | Modulbeschreibung o. Ä. der Zeile öffnen |

- Wie im Browser werden fehlende Filter erst nach dem Studiengang gesetzt;
  Filter, die die Seite nicht anbietet, bleiben beim Seitenstand.
- Die Spalten kommen nach Position aus dem Markup: Info-Spalten `1..n`,
  Status-Badges `A, B, C …`.
- Die Tabelle wird unter der angefragten und der tatsächlich geladenen Auswahl
  gecacht; nach einem Neustart öffnet dieselbe Auswahl ohne Anfrage.
- Im Vollbild geänderte Filter/Spalten gelten nach `Esc` auch im Planer.

### Parallelgruppen

`Enter` auf „Veranstaltungstermine …“ (oder auf einer Veranstaltung ohne
Unterzeilen) holt die Detailseite der Veranstaltung und fügt ihre
Parallelgruppen als Unterzeilen ein:

| Spalte | Inhalt |
| --- | --- |
| `Titel` | Name der Parallelgruppe |
| `1` | regelmäßige Termine, z. B. `Mi 10:15–13:30`; Abweichungen in Klammern (`14-täglich`) |
| `2` | Zugelassene und Plätze, z. B. `13 von 16 zugelassen`; sind Plätze übrig, folgt `(3 frei)` |

Einzeltermine und Ausfalltermine fehlen bewusst. Die Daten stammen aus dem
Seiten-Cache der Veranstaltung (wie bei `g`); `R` auf der Veranstaltung oder
einer ihrer Gruppen holt sie frisch vom Server und ersetzt die Zahlen, denn die
Zahl der Zugelassenen ändert sich laufend. `r` lädt den Planer neu und blendet
die Gruppen wieder aus. Ohne Parallelgruppen öffnet `Enter` wie bisher die
Seite. Die Seite selbst öffnet `g`.

`G` lädt die Parallelgruppen aller sichtbaren Veranstaltungen ohne Gruppen auf
einmal (nacheinander, Gecachtes sofort). Mit dem Zeilenfilter lässt sich das
eingrenzen, zugeklappte Zeilen kommen nach `+` (alle aufklappen) dazu.

Nur Gruppen mit freien Plätzen zeigt der Filter (`/`, Regex an): `\d+ frei` (steht auch in den Vorschlägen).
Er wirkt auf bereits geladene Gruppen.

## Detailseiten

Zeilen mit eigener Seite sind mit ◆ markiert. `g` öffnet sie in der App, z. B.
eine Modulbeschreibung. Detailseiten werden als lesbarer Text gezeigt.

| Taste | Aktion |
| --- | --- |
| `1`–`9` | Registerkarte wählen |
| `i` | Inhaltsverzeichnis an/aus |
| `e` | Export als Markdown |
| `r` | Registerkarte neu laden |
| `o` | Seite im Browser öffnen |
| `Esc` | zurück (z. B. zum Studienplaner) |

Registerkarten haben in HISinOne keine eigenen URLs; der Explorer schickt das
Formular wie der Browser ab und cacht jede Karte einzeln. Tabellen der Karten
erscheinen als Markdown-Tabellen; ein ◆-Link darin öffnet die verlinkte Seite
in der App.
