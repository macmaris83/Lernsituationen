"""Add the reference's explicit submit and retry to the existing situation fieldsets."""
from pathlib import Path
import json
from xml.etree import ElementTree
import re

HERE = Path(__file__).resolve().parent
ASSETS = ("assets/bac-case-rows.js", "assets/bac-case-rows.css")


# Short, case-specific titles for the collapsed rows. The question remains in the editable legend.
TOPICS = {
    'LF01-LS01': ('Ziel des Treffens', 'Jans Informationsbedarf', 'Rolle der Region', 'Ergebnis für Jan'),
    'LF01-LS02': ('Geschäftsbeziehungen', 'Lieferoptionen', 'Schulzes Anliegen', 'Entscheidungskriterien'),
    'LF01-LS03': ('Anliegen des Fachhändlers', 'Zweck der Übersicht', 'Aufgaben in Hamburg', 'Grenzen des Organigramms'),
    'LF02-LS01': ('Kundenanliegen', 'Fehlende Kundendaten', 'Emils nächster Schritt'),
    'LF02-LS02': ('Ziele der Händler', 'Bedarf vor der Empfehlung', 'Zuständigkeiten', 'Gesprächsabschluss'),
    'LF02-LS03': ('Zweck der Entscheidungshilfe', 'Zahlungswege', 'Jans Informationsbedarf'),
    'LF02-LS04': ('Anfrage des Händlers', 'Freigaben', 'Erste Angebotsfassung'),
    'LF02-LS05': ('Reklamationen', 'Prüfung des Zahlungseingangs', 'Ergebnis für den Verkauf'),
    'LF02-LS06A': ('Zweck der Büroübersicht', 'Zeitraum und Budget', 'Interne Fristen', 'Unterlagen für Emma'),
    'LF02-LS06B': ('Vor dem ersten SAP-Beleg', 'Organisationsdaten', 'Erforderliche Nachweise'),
    'LF02-LS07': ('Lieferzusage an HOLZER', 'Abweichende Belegdaten', 'Auftrag von Fahrrad Glocke', 'Beschaffung und Vertrieb'),
    'LF03-LS01': ('Entscheidungsauftrag', 'Bestellmenge und Kosten', 'Zielkonflikt'),
    'LF03-LS02': ('Entscheidung und Umsetzung', 'Warenfluss', 'Verbrauchswert'),
    'LF03-LS03': ('Fällige Vereinbarung', 'Mengen im Wareneingang', 'Meldung und Entscheidung'),
    'LF06-LS01': ('Anruf bei Block', 'Besonderheiten der Bike Arena', 'Unterschiedliche Planungsziele', 'Besprechung um zehn'),
    'LF06-LS02': ('Vorschlag zur K70', 'Artikelauswahl', 'Sortiment je Laden', 'Rückmeldung am Nachmittag'),
    'LF06-LS03': ('Aufbau und Probetermin', 'Licht am Fahrrad', 'Anforderungen an den Aufbau', 'Plan für die Probe'),
    'LF06-LS04': ('Regalplatz am Eingang', 'Suche des Kunden', 'Einwand zum Aufbau', 'Einkauf ohne Beratung'),
    'LF06-LS05': ('Termine der Werbemittel', 'Buchung der Werbeplätze', 'Erfolgskontrolle', 'Inhalt des Werbeplans'),
    'LF06-LS06': ('Zielgruppen', 'Erfolg der Werbemittel', 'Abgleich mit Produktblättern', 'Unterlagen für Jan'),
    'LF06-LS07': ('Stand des Druckauftrags', 'Zeitpunkt der Freigabe', 'Wegweisung auf dem Schild', 'Test in beiden Läden'),
    'LF06-LS08': ('Wünsche der beiden Läden', 'Sebastians Zeitdruck', 'Prüfung vor der Zusage', 'Nächste Aktion'),
    'BUERO': ('Arbeitsbereiche und Standort', 'Störung durch Telefonate', 'Weitere Prüfkriterien', 'Erwartetes Ergebnis'),
}


def replace_once(source, old, new):
    if new in source:
        return source
    if source.count(old) != 1:
        raise ValueError(f"Unexpected case-question engine; expected {old!r} once")
    return source.replace(old, new, 1)


def apply(folder):
    folder = Path(folder)
    office = not (folder / "handlungssituation.html").exists()
    page = folder / ("index.html" if office else "handlungssituation.html")
    runtime = folder / ("app.js" if office else "assets/runtime.js")
    old = runtime.read_text()
    if office:
        marker = "function bindOfficeCaseQuestions() {"
        office_api = """
  window.BAC_OFFICE_CASE = {
    read: key => state.v[key] || '',
    locked: () => readonly || state.done,
    stage(key, value) {
      if (readonly || state.done || !/^case[1-4]$/.test(key)) return;
      state.v[key] = 'draft:' + value;
      save();
    }
  };"""
        new = replace_once(old, marker, marker + office_api)
    else:
        marker = "    answerSituation(id, choice, right) {"
        stage = """    stageSituation(id, choice) {
      if (!(requirements.responses || []).includes(id) || !Number.isInteger(choice) || choice < -1 || choice > 5) return false;
      return session.change(state => {
        if (state.done.includes(id)) return;
        const previous = String(state.responses[id] || '').split(':');
        const first = ['mc','md'].includes(previous[0]) && previous[1] === '0' ? '0' : '-';
        state.responses[id] = 'md:' + first + ':' + choice;
      });
    },
"""
        new = replace_once(old, marker, stage + marker)
        new = replace_once(new, "typeof old === 'string' && old.startsWith('mc:')",
                           "typeof old === 'string' && (old.startsWith('mc:') || old.startsWith('md:0:'))")
    if new != old:
        runtime.write_text(new)
    manifest_id = ElementTree.parse(folder / "imsmanifest.xml").getroot().get("identifier", "").upper().replace("_", "-")
    topics = TOPICS.get("BUERO" if office else manifest_id.removeprefix("BFSDUAL-"), ())
    for name in ASSETS:
        dest = folder / name
        content = (HERE / ("case_rows" + dest.suffix)).read_bytes()
        if dest.suffix == ".js":
            topics_json = json.dumps(topics, ensure_ascii=False)
            content = ("window.BAC_CASE_TOPICS = " + topics_json + ";\n").encode() + content
        if not dest.exists() or dest.read_bytes() != content:
            dest.write_bytes(content)
    markup = page.read_text()
    if ASSETS[0] not in markup:
        page.write_text(replace_once(markup, "</head>", '<link rel="stylesheet" href="' + ASSETS[1] +
                            '"><script defer src="' + ASSETS[0] + '"></script></head>'))
    manifest = folder / "imsmanifest.xml"
    old_manifest = manifest.read_text()
    new_manifest = old_manifest
    for name in ASSETS:
        if not re.search(r'<file\b[^>]*\bhref=["\']' + re.escape(name) + '["\']', new_manifest):
            new_manifest = replace_once(new_manifest, "</resource>", f'<file href="{name}" />\n    </resource>')
    if new_manifest != old_manifest:
        manifest.write_text(new_manifest)
