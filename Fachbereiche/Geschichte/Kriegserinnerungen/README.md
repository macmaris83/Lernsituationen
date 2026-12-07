# Kriegserinnerungen verarbeiten

Neue Lernsituation zur Erinnerung an den Ersten Weltkrieg: Heldenbilder, Trauer,
literarische Verarbeitung und deutsch-französische Versöhnung. Acht Unterrichtsstunden,
ein tradierter Lernweg, sieben Arbeitsaufträge. Ergebnis ist eine kommentierte digitale
Erinnerungstafel mit drei ausgewählten Fällen und einem begründeten Urteil.

Der fortlaufende Master liegt in [Lernpaket](Lernpaket/), Katalog-ID
`GESCHICHTE-KRIEGSERINNERUNGEN`, Paketversion **2.0**, gemeinsamer Formstand **1.8.8**.
Neue, eigene Lernstandskennungen vermeiden eine Vermischung mit vorhandenen LS.

## Herkunft und Pflege

Die Oberfläche und Bedienlogik stammen aus `Fachbereiche/BRC/LG01/LS03` im Branch
`codex/brc-arbeitsauftraege`, Commit
`b8c2f5f594654ddb06eed1e6cfc2e1c16af5ef21` (BRC 2.0). Das ist die neue BRC-Paketfassung;
der gemeinsame Formmaster bleibt 1.8.8. Gemeinsame Änderungen weiterhin ausschließlich
in `Formmaster/` pflegen.

Für diese LS war in den verfügbaren Beständen kein vorhandenes Inhaltsmaster
„Kriegserinnerungen“ auffindbar. Die Einheit wurde daher neu ausgearbeitet, nicht aus
einem Reimann- oder IMS-Original übertragen. Historische Kurzquellen, redaktionelle
Erläuterungen und aktuelle Ortsfotografien sind im Material unterscheidbar. Fundstellen
und Bildlizenzen stehen unmittelbar am Material sowie in den Lehrkräftehinweisen.

- Inhaltliche Ersterzeugungsquelle: `tools/kriegserinnerungen_content.json`
- Paketgenerator: `tools/build_kriegserinnerungen.py`
- A4-Druck und phasenweise GoodNotes-Dateien: `tools/build_kriegserinnerungen_pdfs.py`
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
