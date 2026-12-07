# Kriegserinnerungen verarbeiten

Lernsituation zur filmischen und literarischen Verarbeitung des Ersten Weltkriegs.
Im Mittelpunkt steht die vollständige Sichtung und Analyse von Edward Bergers
**„Im Westen nichts Neues“ (2022)** in der Phase **Informieren**. Kurze Auszüge aus
Remarques Roman dienen in späteren Phasen als Vergleichsgrundlage; die vollständige
Romanlektüre ist nicht vorgesehen.

Acht Unterrichtsstunden à 45 Minuten **einschließlich der 148 Minuten Filmsichtung**,
ein tradierter Lernweg und sieben Arbeitsaufträge. Ergebnis ist ein begründeter
Filmbeitrag von **500–600 Wörtern** für das Programm eines schulischen Kinoabends.
Die Aufgaben verteilen sich auf die sechs Arbeitsphasen mit **2/1/1/1/1/1** Aufträgen.

Der fortlaufende Master liegt in [Lernpaket](Lernpaket/), Katalog-ID
`GESCHICHTE-KRIEGSERINNERUNGEN`, Paketversion **2.1**, gemeinsamer Formstand **1.8.8**.
Die vorhandenen Paket-, Speicher- und Aufgabenkennungen bleiben erhalten. Die
inhaltliche Neufassung wird mit einem ausdrücklichen Vorher-/Nachher-Vergleich
dokumentiert; sie ist keine Aufgabenbündelung.

## Herkunft und Pflege

Die Oberfläche und Bedienlogik stammen aus `Fachbereiche/BRC/LG01/LS03` im Branch
`codex/brc-arbeitsauftraege`, Commit
`b8c2f5f594654ddb06eed1e6cfc2e1c16af5ef21` (BRC 2.0). Das ist die neue BRC-Paketfassung;
der gemeinsame Formmaster bleibt 1.8.8. Gemeinsame Änderungen weiterhin ausschließlich
in `Formmaster/` pflegen.

Für diese LS war in den verfügbaren Beständen kein vorhandenes Inhaltsmaster
„Kriegserinnerungen“ auffindbar. Die Einheit wurde daher neu ausgearbeitet, nicht aus
einem Reimann- oder IMS-Original übertragen. Version 2.1 setzt den beauftragten
Filmfokus und den gezielten literarischen Vergleich um.

## Materialien und Quellen

| Material | Funktion |
| --- | --- |
| M1 · Den Film beobachten | Beobachtungen während und unmittelbar nach dem Film festhalten. |
| M2 · Werkzeug: Filmsprache untersuchen | Filmische Gestaltung anhand konkreter Szenen untersuchen. |
| M3 · Romanimpuls: Der Gegner wird zum Menschen | Kurzer literarischer Vergleich für die spätere Urteilsbildung. |
| M4 · Romanimpuls: Ein anderer Schluss | Romanende und Filmschluss gezielt gegenüberstellen. |
| M5 · Historischer Rahmen und Filmfiktion | Darstellung, historische Einordnung und Grenzen des Films unterscheiden. |
| M6 · Programmbeitrag: Produkt und Prüfraster | Filmbeitrag verfassen, prüfen und überarbeiten. |

Der Film ist der zentrale Untersuchungsgegenstand. Das Paket enthält den
Sichtungsleitfaden und die Analysehilfen, keine eingebettete Filmdatei. Kurze
Originalzitate aus dem Roman sind von redaktionellen Zusammenfassungen und
Arbeitsmaterialien getrennt gekennzeichnet. Die Materialien ersetzen keine
vollständige Romanlektüre und setzen eine solche auch nicht voraus. Fundstellen,
Filmzugang und Hinweise für die Lehrkraft stehen unmittelbar am Material sowie
in den Lehrkräftehinweisen.

Verwendete Fundstellen:

- [Netflix: Im Westen nichts Neues (2022)](https://www.netflix.com/de/title/81260280) – Zugang zum Film.
- [DFF / filmportal.de: Filmangaben](https://www.filmportal.de/film/im-westen-nichts-neues_c094a8c9f4b540ebb27860d4f3a2dc2f) – Fassung und Produktionsdaten.
- [kinofenster: Filmbesprechung zur Fassung von 2022](https://www.kinofenster.de/filme/filme-des-monats/im-westen-nichts-neues/50055/im-westen-nichts-neues) – filmische Einordnung.
- [Cambridge Assessment: veröffentlichtes Romanzitat, S. 7](https://www.cambridgeinternational.org/Images/607709-june-2019-question-paper-04.pdf#page=7) – Beleg zur Trichterszene in M3.
- [Deutschlandradio: Zitat der Roman-Schlusspassage](https://www.hoerspielundfeature.de/oktober-1918-im-westen-nichts-neues-2-100.html) – Beleg zum Romanende in M4.
- [Bundesarchiv: Waffenstillstand von Compiègne](https://www.bundesarchiv.de/themen-entdecken/online-entdecken/dokumente-zur-zeitgeschichte/waffenstillstand-von-compiegne/) – historischer Rahmen für M5.

## Technische Pflege

- Inhaltliche Ersterzeugungsquelle: `tools/kriegserinnerungen_content.json`
- Paketgenerator: `tools/build_kriegserinnerungen.py`
- A4-Druck und phasenweise GoodNotes-Dateien: `tools/build_kriegserinnerungen_pdfs.py`
- Inhaltsrevision 2.0 → 2.1: [Vergleich der Fortschrittsmetadaten](../../../tools/fixtures/kriegserinnerungen-content-revision-2.1.json)
- Aktueller Export: `Downloads/GESCHICHTE-KRIEGSERINNERUNGEN/`

Die Generatoren dienen einer bewusst angeforderten Neuerzeugung. Zuvor Änderungen
aus Master und Editor in die Inhaltsquelle übernehmen; ein Generatorlauf kann diese
sonst überschreiben. Der normale Katalogexport führt keinen Inhaltsgenerator aus.
Nach redaktionellen Änderungen müssen HTML, `lesson-data.js`, Fortschrittsmetadaten
und PDFs zueinander passen. Lehrkräfteantworten gehören nicht in den Schüler-Gesamtdruck.

## Prüfung und Export

```bash
node tools/test_form185.cjs
python3 -m unittest discover -s tools -p 'test_form_master.py'
python3 tools/check_history_simplification.py
python3 tools/check_traditional_paths.py
python3 tools/form_master.py check
node tools/test_form185_browser.cjs
python3 tools/master.py export --id GESCHICHTE-KRIEGSERINNERUNGEN
python3 tools/master.py check --archives
```

Für den Browserlauf wird die zum installierten Playwright passende Chromium-Version
benötigt. Lokale SCORM-Tests simulieren das LMS; eine Prüfung in Moodle ist ein
separater Schritt nach dem tatsächlichen Upload.
