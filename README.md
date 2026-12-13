# Lernsituationen · aktuelle Master

Hier werden dieselben Master fortlaufend weiterentwickelt. Jeder Master hat einen festen
Ordner, eine sichtbare Versionsnummer wie **1.2** und genau **eine aktuelle SCORM-ZIP**.
Frühere Fassungen bleiben in der Git-Historie nachvollziehbar.

**[Aktuelle Pakete herunterladen →](Downloads/README.md)**

| Bereich | Arbeitsstand |
|---|---|
| BRC · BioCasa OS | [Lernunternehmen: Quellcode, Tests und Codex-Einstieg](Fachbereiche/BRC/BioCasaOS/) |
| BRC · BioCasa LG01 | [Sechs Lernsituationen](Fachbereiche/BRC/LG01/) |
| BFS dual · Wirtschaft | [50 Lernpakete](https://github.com/macmaris83/Lernsituationen/blob/codex/bfsdual-lf01-lf03-global-bike/Fachbereiche/BFSdual/README.md) · 1. Halbjahr [Theorie](https://github.com/macmaris83/Lernsituationen/blob/codex/bfsdual-lf01-lf03-global-bike/Fachbereiche/BFSdual/README.md#hj1-theorie) / [Praxis](https://github.com/macmaris83/Lernsituationen/blob/codex/bfsdual-lf01-lf03-global-bike/Fachbereiche/BFSdual/README.md#hj1-praxis) · 2. Halbjahr [Theorie](https://github.com/macmaris83/Lernsituationen/blob/codex/bfsdual-lf01-lf03-global-bike/Fachbereiche/BFSdual/README.md#hj2-theorie) / [Praxis](https://github.com/macmaris83/Lernsituationen/blob/codex/bfsdual-lf01-lf03-global-bike/Fachbereiche/BFSdual/README.md#hj2-praxis) |
| BFS Dual · LF01–03 | [Zehn Lernpfadübungen für Lernfeld 1 bis 3](Fachbereiche/BFSdual/Lernpfaduebungen/) |
| Sozialpädagogik | [30 Lernpfadübungen](Fachbereiche/Sozialpaedagogik/Lernpfaduebungen/) |
| ReNo | [Fachbereich mit Einstieg zum LS-Master](Fachbereiche/ReNo/) |
| Geschichte | [Identität und Nation sowie sechs Julikrise-Rollenpakete](Fachbereiche/Geschichte/) |
| Gemeinsame Vorlagen | [LS-Master im BRC-Design](Vorlagen/LS-Master/) · [Tradiert](Vorlagen/Lernsituation_tradiert/) · [Fünf Lernwege](Vorlagen/Lernsituation_fuenf_Lernwege/) · [Lernpfadübung](Vorlagen/Lernpfaduebung/) |
| Materialoberflächen | [Materialvorlagen](Materialvorlagen/) |

## Mit Codex weiterarbeiten

Alle registrierten Lernsituationen und ihre Vorlagen verwenden
den gemeinsamen **[Formmaster 1.8.8](Formmaster/README.md)**, abgeleitet aus
„Identität und Nation“ 1.8.8. Gestaltungsänderungen werden dort einmal gepflegt und
beim Export sowie durch GitHub Actions automatisch in alle Lernsituationen übernommen.
Die Paketversionen sind davon unabhängig und stehen im [Downloadkatalog](Downloads/README.md).
Materialzugriff, kompakte XP oben rechts und im Aufgabenfokus sowie der ausdrücklich
bestätigte Paketabschluss stehen in allen Varianten bereit. Bestehende Aufgaben, Speicherkennungen und
Bewertungsbudgets bleiben erhalten. Pakete ohne eigenen Fachbegriffscheck zeigen
die vorhandenen 25 Aufgaben- und 15 Handlungssituations-XP, ohne zusätzliche
Begriffsaufgaben oder erfundene Punkte einzuführen.

Die eigenständigen Lernpfadübungen und BioCasa OS führen ihre eigenen Versionen.
ReNo enthält bislang keinen registrierten Lernsituationsmaster.

1. Den aktuellen Stand von `main` holen. In einem sauberen Checkout: `git pull --ff-only`.
   Lokale Änderungen zuerst erhalten und abstimmen; niemals durch Reset verwerfen.
2. In [master-katalog.json](master-katalog.json) den Eintrag anhand der festen Kennung
   auswählen. Dort steht der einzige verbindliche Masterpfad.
3. Diesen Master bearbeiten, seine Kennungen und Lernstände erhalten und die
   fachlichen/UI-Prüfungen aus `AGENTS.md` durchführen.
4. Die sichtbare Version erhöhen, aus dem aktuellen Master exportieren und prüfen:

```bash
python tools/master.py set-version BRC-LG01-LS03 1.1
python tools/master.py export --id BRC-LG01-LS03
python tools/master.py check --archives
```

`1.1` ist ein Beispiel für den ersten Schritt nach dem hier eingeführten Stand `1.0`.
Die folgenden Änderungen verwenden `1.2`, `1.3` usw. Bei grundlegenden Änderungen
kann die erste Zahl erhöht werden, etwa auf `2.0`. Die SCORM-Version bleibt davon
unabhängig **1.2**. Ordner und Aufgaben-/Speicherkennungen erhalten keinen Versionszusatz.

Der Export liest die aktuellen Dateien aus dem Master. Bei Änderungen unter derselben
bereits exportierten Versionsnummer stoppt er mit einem Hinweis. Nach erfolgreichem
Export wird die vorherige ZIP im Ausgabeordner ersetzt. Die Downloadübersicht folgt
dem Katalog; sie wählt keine Datei anhand von Datum, Dateiname oder alphabetischer Sortierung.

Nach Änderungen auf `main` prüft und aktualisiert der Workflow
„Aktuelle SCORM-Pakete“ die Downloads. Erst der erfolgreiche Lauf bestätigt den
aktuellen Export. Automatische Nutzer prüfen zusätzlich `master.py check --archives`.

### BioCasa OS fortsetzen

Der feste Projektordner ist `Fachbereiche/BRC/BioCasaOS`; seine [AGENTS.md](Fachbereiche/BRC/BioCasaOS/AGENTS.md) und [STATUS.md](Fachbereiche/BRC/BioCasaOS/STATUS.md) beschreiben die didaktischen Regeln und offenen Prüfungen. Die Oberfläche ist ein eigenständiges Rechnungswesen-Lernunternehmen.

```bash
npm --prefix Fachbereiche/BRC/BioCasaOS test
python3 Fachbereiche/BRC/BioCasaOS/scripts/project.py check --archive
```

Der übernommene Sites-Stand `0.10.0` heißt im zweistelligen Paketkatalog `0.10`; Lernstandskennungen bleiben unverändert. GitHub enthält den fortzuführenden Quellcode. Die bestehende private Website und installierte Moodle-Aktivitäten werden durch einen Push nicht automatisch ersetzt.

## Arbeitsweise und neue Fächer

Die freigegebene Gestaltung, Bedienung, vollständige Handlung, Materialzugriff,
Lehrkräftemodus und SCORM-Technik gelten weiter. Lernpfadübungen behalten ihre
eigenständige Mechanik. Weitere Fachbereiche erhalten denselben Aufbau; ihre Inhalte
und fachliche Gliederung bleiben eigenständig.

Details: [Master bearbeiten und erweitern](MASTER.md).

Die sichtbaren Nummern starten bei dieser organisatorischen Umstellung mit `1.0`.
Das setzt weder fachliche Inhalte noch SCORM-Lernstände zurück. Bereits hochgeladene
Moodle-Pakete müssen weiterhin durch einen neuen Import ersetzt werden.

