"""Rewrite displayed answer alternatives in the case and the terminology check."""
import json
from difflib import SequenceMatcher
from math import log
from pathlib import Path
import re

from lxml import html

from terms_content import FIELD, key, normalized, vocabulary

HERE=Path(__file__).parent
POSITIVE=json.loads((HERE/'affirmative_answers.json').read_text())
POSITIVE['Das Geschäft bringt keine rechtlichen Nachteile mit sich.']='Die Person erhält rechtliche Vorteile oder bleibt rechtlich gleichgestellt.'
CASE={
    'BFSDUAL-LF01-LS01-T03': [
        'Jan Richter und Sarah Huber bereiten ein Netzwerktreffen vor, um Geschäftskontakte in Ostfriesland zu knüpfen.',
        'Sarah Huber und das Logistikteam bereiten einen Standortwechsel vor, um den Vertrieb in Ostfriesland aufzubauen.',
        'Jan Richter und die Verwaltung bereiten eine interne Schulung vor, um das Verkaufsteam auf Gespräche vorzubereiten.'],
    'BFSDUAL-LF01-LS01-T04': [
        'Jan benötigt eine Liste der Mitarbeitenden an den beiden bestehenden Standorten.',
        'Jan benötigt einen Überblick über regionale Betriebe und ihre wirtschaftlichen Leistungen.',
        'Jan benötigt eine Übersicht über die Preise der aktuell laufenden Aufträge.'],
    'BFSDUAL-LF01-LS01-T05': [
        'Ostfriesland ist ein bestehender Standort. Hamburg ist ein Absatzmarkt, den Global Bike beliefern möchte.',
        'Ostfriesland ist als neuer Standort vorgesehen. Global Bike plant, Heidelberg durch diesen Standort zu ersetzen.',
        'Ostfriesland ist eine Region für neue Geschäftskontakte. Hamburg und Heidelberg sind die bestehenden Standorte.'],
    'BFSDUAL-LF01-LS01-T06': [
        'Ein Betriebsprofil mit Vergleich und Stichpunkten für das regionale Netzwerktreffen.',
        'Eine verbindliche Bestellung mit Mengen und Preisen für einen ausgewählten Betrieb.',
        'Einen neuen Lieferplan mit Terminen und Mengen für Hamburg und Heidelberg.'],
    'BFSDUAL-LF01-LS03-T03': [
        'Mountainbikes und Zubehör sowie Auskünfte zu Liefermöglichkeiten, Kosten und umweltfreundlichem Versand.',
        'Gravelbikes und Ersatzteile sowie Auskünfte zu einem Termin und Inhalt einer Schulung.',
        'Büroausstattung und Regalsysteme sowie Auskünfte zu Lagergebühren und Wartung der Einrichtung.'],
    'BFSDUAL-LF03-LS02-T03': [
        'Peter Schwarz und Hans-Werner Schoor entscheiden. Ali Gül aus Lager und Logistik unterstützt die Umsetzung.',
        'Ali Gül trifft die Entscheidung. Die Verkaufsabteilung unterstützt ihn mit ihrer Einschätzung der Lagerbestände.',
        'Die Lieferanten treffen die Entscheidung. Die Geschäftsführung unterstützt sie bei der Umstellung der Standorte.'],
    'BFSDUAL-LF02-LS05-T05': [
        'Eine Übersicht über die neuen Einzelhandelspreise der betroffenen Fahrräder im laufenden Vertriebsprozess.',
        'Eine Übersicht über die Bestände der betroffenen Fahrräder an ihren jeweiligen Lagerplätzen.',
        'Eine Arbeitshilfe für die Prüfung der Belegkette vom Kundenkontakt bis zur Zahlung.'],
    'BFSDUAL-LF02-LS03-T05': [
        'Aus welchem Herstellungsort das ausgewählte Zubehör für den Verkauf im Fahrradladen stammt.',
        'Welche Farbe das ausgewählte Fahrrad für den Kauf in der Filiale hat.',
        'Ob die Eltern vorher zugestimmt haben oder erst im Anschluss vom Kauf erfahren.'],
    'BFSDUAL-LF02-LS03-T04': [
        'Vorauszahlung per Überweisung am Bestelltag.',
        'Sofortzahlung, Rechnung und Ratenzahlung.',
        'Barzahlung und Kartenzahlung am Folgetag.'],
    'BFSDUAL-LF02-LS02-T03': [
        'Einer achtet auf den Preis, einer auf Qualität für sportliche Nutzer, einer will sein Sortiment erweitern.',
        'Alle drei wollen ein identisches, günstiges Modell und richten die Auswahl am niedrigsten Einkaufspreis aus.',
        'Alle drei wollen ihre bestehenden Lieferverträge kündigen und danach gemeinsam ihre Lieferbedingungen neu verhandeln.'],
    'BFSDUAL-LF02-LS04-T03': [
        'Ein schriftliches Angebot für 20 silberne Deluxe Touringbikes mit Preisen, Rabatt, Bedingungen und Gültigkeit.',
        'Eine schriftliche Rechnung für zehn gelieferte Tourenräder mit Einzelpreisen, Versandkosten, Zahlungstermin und Empfängeranschrift.',
        'Ein Gespräch über die Bereitstellung von zwei Demorädern mit Angaben zu Abholung, Transport und Rückgabe.'],
    'BFSDUAL-LF02-LS06B-T03': [
        'Du ordnest die Belege, erklärst ihre Aufgaben und verschaffst dir einen Überblick über den Ablauf.',
        'Du schätzt die Erlöse, buchst die erwarteten Zahlungen und vergleichst anschließend die Buchungen der drei Fälle.',
        'Du legst für jeden Kunden Stammdaten an und ergänzt Adressen, Ansprechpartner und die gewünschten Zahlungsbedingungen.'],
    'BFSDUAL-LF02-LS06B-T05': [
        'Drei Angebotsübersichten mit geschätzten Systemnummern und einem geplanten Zahlungstermin für jeden Kunden.',
        'Ein gemeinsamer Laufzettel mit allen Kunden, Belegnummern und Werten in derselben Übersicht.',
        'Drei getrennte Laufzettel mit den tatsächlich erzeugten Belegnummern und geprüftem Zahlungsstatus.'],
}


def transform(source, *, terms=False, balanced=None):
    def fieldset(match):
        field=html.fromstring(match[0])
        case=field.get('data-situation-question') or field.get('data-bfs-office-case')
        if not case and not (terms and field.get('data-edit-check','').startswith('begriffstraining.html')):
            return match[0]
        labels=field.xpath('./label')
        new=CASE.get(case) or (balanced or {}).get(key(field))
        updated=False
        for i,label in enumerate(labels):
            text=' '.join(label.text_content().removeprefix('○ ').split())
            replacement=new[i] if new else POSITIVE.get(text)
            if not replacement or text==replacement:
                continue
            child=label[-1] if len(label) else None
            if child is None:
                label.text=replacement
            elif child.tag=='input' or (child.text or '').strip()=='○':
                child.tail=' '+replacement
            else:
                child.text=replacement
            updated=True
        return html.tostring(field,encoding='unicode',with_tail=False) if updated else match[0]
    return FIELD.sub(fieldset,source)


def balance_terms(source):
    fields=[html.fromstring(item[0]) for item in FIELD.finditer(source)]
    roster={key(f):([label.text_content().strip() for label in f.xpath('./label')],int(f.get('data-right',f.get('data-answer','0'))))
            for f in fields if f.xpath('./label/input[@type="radio"]')}
    pool={normalized(values[right]):values[right] for values,right in roster.values()}
    corrected={}
    for field,(values,right) in roster.items():
        lengths=[len(text.split()) for text in values]
        if max(lengths)/min(lengths)<=2:
            continue
        answer=values[right]
        largest=max(2,round(lengths[right]*1.4));smallest=max(1,round(lengths[right]*.72))
        adjusted=values.copy()
        for i,length in enumerate(lengths):
            if i==right or smallest<=length<=largest:
                continue
            terms=vocabulary(values[i]) | vocabulary(answer)
            def fitness(candidate):
                return 2*sum((terms & vocabulary(candidate)).values())-abs(log(len(candidate.split())/lengths[right]))
            candidates=[candidate for candidate in pool.values() if smallest<=len(candidate.split())<=largest
                        and all(SequenceMatcher(None,normalized(candidate),normalized(existing)).ratio()<.83 for existing in adjusted)]
            if candidates:
                adjusted[i]=max(candidates,key=fitness)
        corrected[field]=adjusted
    return corrected


def apply(folder, office):
    if office:
        file=folder/'data.js'
        prefix,body=file.read_text().split('=',1)
        data=json.loads(body.strip().rstrip(';'))
        data['pages']['handlungssituation']=transform(data['pages']['handlungssituation'])
        for q in data['quiz0']:
            q['o']=[POSITIVE.get(option,option) for option in q['o']]
        file.write_text(prefix+'='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
    else:
        case=folder/'handlungssituation.html'
        case.write_text(transform(case.read_text()))
        glossary=folder/'begriffstraining.html'
        positive=transform(glossary.read_text(),terms=True)
        balanced=balance_terms(positive)
        glossary.write_text(transform(positive,terms=True,balanced=balanced))
    pdf=folder/'druckansicht.html'
    pdf.write_text(transform(pdf.read_text(),terms=True,balanced=None if office else balanced))
