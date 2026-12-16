# BioCasa · BRC LG01 · Plug-and-Play-Reihe

Die Reihe setzt den bereitgestellten narrativen Reihenplan mit der zuletzt
freigegebenen Oberfläche und SCORM-Technik um. Sechs Lernsituationen umfassen
zusammen **74 Unterrichtsstunden**. Die aktuellen Schülerpakete verwenden den
tradierten Lernweg W1. In Version 2.0.12 enthalten die 36 Aufgabenphasen zusammen 73 Arbeitsaufträge.
Jeder Auftrag beginnt mit einem fett gesetzten Operator. Im zweiten Absatz steht, woran sich das erwartete Ergebnis erkennen lässt.

| LS | Lernsituation | Umfang | SCORM-Paket |
|---|---|---:|---|
| 01 | Eine Geschäftsidee entwickeln | 12 UStd. | [Aktuelle ZIP](../../../Downloads/README.md) |
| 02 | Eine Unternehmensberatung besuchen | 8 UStd. | [Aktuelle ZIP](../../../Downloads/README.md) |
| 03 | Einen Business-Plan erstellen | 18 UStd. | [Aktuelle ZIP](../../../Downloads/README.md) |
| 04 | Bei Business-Angels pitchen | 6 UStd. | [Aktuelle ZIP](../../../Downloads/README.md) |
| 05 | Ein Unternehmen gründen | 14 UStd. | [Aktuelle ZIP](../../../Downloads/README.md) |
| 06 | Geschäfte abwickeln | 16 UStd. | [Aktuelle ZIP](../../../Downloads/README.md) |

[Aktuelle Paketübersicht](../../../Downloads/README.md): Pro Lernsituation wird
genau die im Master-Katalog eingetragene Version angeboten. In Moodle jede ZIP
als eigene SCORM-Aktivität hochladen.

## Lernweg und Unterricht

W1 ist der tradierte, stark geführte Lernweg. Die Lehrkraft kann die
Aufgaben im Editor für den Unterricht anpassen und als SCORM-Paket exportieren.

Die Handlungssituation und ihre fallbezogenen Kurzprüfungen führen in die
Aufgabenphasen. Die fünf Kurzprüfungen pro LS enthalten jeweils sechs
Antwortmöglichkeiten mit einer begründet richtigen Antwort. Anschließende
Phasen öffnen erst nach Abschluss der vorherigen Aufgaben. Der Fokus zeigt den
vollständigen Auftrag, Kompetenz, Uhr, Arbeitsform und KI-Hilfe. Erledigt markieren
und Weiter klicken sind zwei getrennte Handlungen. Materialwechsel erhält den
Bezug zur konkreten Aufgabe und zum Lernweg. Aus dem Material führt nur der
schwebende Button zur Aufgabe zurück; die Phasenübersicht bleibt unterhalb des
Materials erreichbar. Im Aufgabenfokus, in der Handlungssituation und in den Materialien öffnen markierte Fachbegriffe den passenden Glossareintrag. Nur der ausgewählte Begriff erscheint mit einem eingerückten, hellgrünen BioCasa-Beispiel. Die Phase Reflektieren zeigt die erreichten XP, erledigten Aufgaben und richtig beantworteten Fallfragen.

## Arbeitshefte, Druck und Bearbeitung

Die GoodNotes-Phasenblätter, die Arbeitshefte und der A4-Gesamtdruck enthalten für jede Aufgabe den passenden Schreibraum mit Zeilen oder 7-mm-Karos. Längere Arbeitsprodukte erhalten bei Bedarf Platz über mehrere Seiten.

Jede Aufgabenphase bietet ihre eigenen GoodNotes-Seiten. Je Paket gibt es sechs
Phasen-PDFs und ein zusammengeführtes Arbeitsheft.

Das Druckersymbol unten rechts öffnet die aktuelle Druckansicht. Die
Gesamtdruck-PDF enthält Orientierung, Handlungssituation, die Aufgaben und
sämtliche Materialien. Die mitgelieferten PDFs greifen den aktuellen
Aufgabenstand auf. Individuell gespeicherte Editoränderungen erscheinen in
der aktuellen Druckansicht.

Der [Reihenplan](quellen/Reihenplan.md) ist die fachliche Grundlage für
Aufgaben, Fallgeschichte, Materialien und Sicherung. Die Arbeitsaufträge
wurden für Version 2.0 redaktionell verdichtet.
Kompetenzen sind ohne fachliche Kürzung in die Ich-Perspektive übertragen.
Aufgabenzeiten sind zusätzliche Orientierungsvorschläge, deren Summe pro Weg
genau zum Phasenbudget passt, einschließlich halber Unterrichtsstunden.
Erwartungshorizont, Operatoren, Lehrkräftehinweise und Qualitätscheck stehen in
der Lehrkräftefassung. Die Hinweise zu KI-freien Arbeitsanteilen und erlaubtem
KI-Coaching bleiben im Quelltext erhalten; die KI-Hilfe stellt keine fertige
fachliche Lösung bereit und ersetzt keine amtliche Rechtsquelle.

## Technik und Prüfung

SCORM 1.2 startet über `scorm.html`. Jede LS hat eigene Lernstands- und
Kompetenzkennungen. Moodle-Abschluss, gespeicherte Aufgaben, Wiederaufnahme und
Kompetenzberichte verwenden die freigegebene Schnittstelle. Das Hintergrundbild
ist lokal enthalten und bleibt beim Scrollen stehen. Eine reine Zeitänderung
wird bei Aufgabensignaturen ausgeklammert.

Chromium- und SCORM-API-Prüfungen sind im
[Prüfbericht](../../../Pruefberichte/BRC_LG01_Reihe_Pruefung.md) dokumentiert.
Native Moodle-App, GoodNotes-Übergabe und die AIS-Anmeldung benötigen weiterhin
eine Prüfung im tatsächlichen Unterrichtssystem. GitHub-Änderungen aktualisieren
bereits hochgeladene Moodle-Pakete nicht automatisch.

## Aktuellen Master exportieren

Der aktuelle Arbeitsstand liegt unmittelbar in `LS01` bis `LS06`. Änderungen an
diesen Mastern bleiben beim normalen Export erhalten:

```bash
python tools/master.py export --all
```

Die Quellen unter `quellen/` dokumentieren die ursprüngliche Generierung. Eine
vollständige Neuerzeugung überschreibt die Master einschließlich Konfiguration
und erfolgt ausschließlich nach einer bewussten Entscheidung und Übernahme aller
zwischenzeitlichen Bearbeitungen in die Quellen bzw. den Generator:


```bash
python tools/build_brc_series.py --regenerate-masters
python tools/verify_brc_editorial.py
python tools/verify_brc_series.py --source Fachbereiche/BRC/LG01/quellen/Reihenplan.md
```

Benötigt werden Python 3, Pandoc, lxml, PyMuPDF, Playwright und Chromium unter
`/usr/bin/chromium`; Node prüft JavaScript. Die Erstellung nutzt die vorhandene
Cloud-Umgebung und startet ihren lokalen PDF-Prüfserver selbst.

## Überarbeitung mit den gelieferten Bildern

Je Lernsituation sind das zugehörige Orientierungs- und Handlungssituationsbild unverändert enthalten. Die Orientierung zeigt keinen Einordnungsblock und keine Lernwegübersicht; vier weitere Kompetenzen stehen neben dem Netz als 2×2-Raster. Prüfkriterien, Rückmeldung und Überarbeitung bilden gemeinsam einen einzigen Auftrag. Reflexionsfragen sind gemeinsam dargestellt, und die Symbole nennen die passende Arbeitsform pro Auftrag. Die sechs MC-Antworten stehen einzeln untereinander.

Die aktualisierten Pakete können alte Lernstände derselben sechs BioCasa-Pakete übernehmen. Eine zusammengefasste Aufgabe wird dabei nur als erledigt übernommen, wenn alle früheren Teile erledigt waren. Unvollständige Prüfblöcke bleiben offen. Die sechs LS-Kennungen und Kompetenzberichte bleiben dieselben. Bei Paketänderung in Moodle die bestehenden Einstellungen zum Speichern oder Zurücksetzen von Versuchen beachten.

## LS04 · Verkürzter Business-Angel-Pitch

Für neun Aufgaben im tradierten Lernweg sind sechs Unterrichtsstunden vorgesehen. Der Pitch umfasst höchstens fünf Folien und dauert vier Minuten. Für Rückfragen stehen zwei Minuten zur Verfügung. Die detaillierte Kredit-/Leasinganalyse entfällt. Materialien, Kurztest, Lösungen und PDF-Arbeitshefte sind auf dieselbe Fassung abgestimmt.

Die Paketidentität und Kompetenzkennungen bleiben erhalten. Die inhaltlich neuen Aufgaben, Orientierung und Einstiegsfragen erhalten neue Signaturen und gelten daher nicht automatisch durch alte Haken als erledigt. Kompetenzreflexionen bleiben gespeichert.
