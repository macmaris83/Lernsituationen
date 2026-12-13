"""Apply the uploaded BRC LG01 LS03 orientation profile to a BFS dual lesson.

apply(folder) updates the statically rendered orientation, including the office
single-page lesson's JSON-backed orientation. Only the competency section is
rewritten; stored progress and phase work are independent of this component.
"""
import json
import math
import re
import shutil
from html import escape
from pathlib import Path

from lxml import html

LABELS = ('Fachkompetenz', 'Personalkompetenz', 'Sozialkompetenz', 'Methodenkompetenz', 'Medienkompetenz')
MARKER = 'data-bac-organisation'
SHEET = 'assets/bac-organisation.css'


def inner(node):
    return escape(node.text or '') + ''.join(html.tostring(child, encoding='unicode') for child in node)


def attributes(node):
    return ''.join(f' {key}="{escape(value, quote=True)}"' for key, value in node.attrib.items())


def radar(weights):
    """The supplied BRC LS03 reference uses five equal guide rings and five axes.

    BRC's chart has a 104-unit outer radius. Scale each BFS source weight
    against its own maximum (6) so that endpoints represent the actual case.
    """
    def point(index, radius):
        angle = (2 * index / len(LABELS) - .5) * math.pi
        return (150 + radius * math.cos(angle), 145 + radius * math.sin(angle))

    def points(radii):
        return ' '.join('{:.1f},{:.1f}'.format(*point(i, r)) for i, r in enumerate(radii))

    groups = ['<g transform="translate(60 20)">']
    for ring in range(1, 6):
        stroke = 'rgba(23,58,99,.42)' if ring == 5 else 'rgba(23,58,99,.17)'
        fill = 'rgba(0,155,217,.035)' if ring == 5 else 'none'
        groups.append(f'<polygon data-level="{ring}" points="{points([104 * ring / 5] * 5)}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
    for index in range(len(LABELS)):
        x, y = point(index, 104)
        groups.append(f'<line class="bac-axis" x1="150" y1="145" x2="{x:.1f}" y2="{y:.1f}" stroke="rgba(23,58,99,.19)"/>')
    radii = [104 * weight / 6 for weight in weights]
    groups.append(f'<polygon data-bac-weights="{" ".join(map(str, weights))}" points="{points(radii)}" fill="rgba(175,202,11,.29)" stroke="#009BD9" stroke-width="3"/>')
    for index, radius in enumerate(radii):
        x, y = point(index, radius)
        groups.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#fff" stroke="#009BD9" stroke-width="2.4"/>')
    groups.append('</g><g fill="#173a63" font-family="Avenir Next,Segoe UI,Arial,sans-serif" font-size="11.5" font-weight="800" text-anchor="middle">')
    for label, (x, y) in zip(LABELS, ((210,43),(355,124),(282,273),(135,273),(65,124))):
        groups.append(f'<text class="bac-axis-label" x="{x}" y="{y}">{label}</text>')
    groups.append('</g>')
    descriptor = ', '.join(f'{label} {v} von 6' for label, v in zip(LABELS, weights))
    return ('<figure class="weight-radar orientation-competence-chart"><svg data-bac-net="" '
            'viewBox="0 0 420 350" role="img" aria-labelledby="bac-net-title bac-net-values">'
            '<title id="bac-net-title">Kompetenzradar der Lernsituation</title>'
            f'<desc id="bac-net-values">{descriptor}.</desc>{"".join(groups)}</svg></figure>')


def profile(rows, note, heading='Kompetenzprofil', extra=''):
    """Rows contain numeric emphasis, editable paragraph attributes, and source HTML."""
    values = [r[0] for r in rows]
    def text(index):
        _, attrs, content = rows[index]
        return f'<p{attrs}>{content}</p>'
    cards = ''.join(f'<article class="card competence-row"><h3>{label}</h3>{text(i)}'
                    f'<small>Gewichtung {values[i]} / 6</small></article>'
                    for i, label in enumerate(LABELS) if i)
    return (f'<section class="card competence-overview bac-organisation" {MARKER}=""><h2>{heading}</h2>'
            '<aside class="orientation-priority"><h3>Vorrangige Kompetenz · Fachkompetenz</h3>'
            f'{text(0)}<small>Gewichtung {values[0]} / 6</small></aside>'
            '<div class="competence-profile orientation-competence-layout">'
            f'{radar(values)}<div class="competence-cards orientation-competencies orientation-competence-list">{cards}'
            f'</div></div><div class="bac-net-note">{note}</div>{extra}</section>')


def from_table(match):
    block = html.fromstring(match.group())
    tables = block.xpath('.//table[.//th[contains(.,"Fachkompetenz")]]')
    if not tables:
        return match.group()
    table = tables[0]
    rows = []
    for label in LABELS:
        row = next((r for r in table.xpath('.//tr')
                    if label in ''.join(r.xpath('./th[1]//text()'))), None)
        if row is None:
            raise ValueError(f'Fehlender Kompetenzbereich {label}')
        first, statement = row.findall('td')
        parsed = re.fullmatch(r'\s*([1-6])\s*/\s*6\s*', first.text_content())
        if not parsed:
            raise ValueError(f'Unbekannte Gewichtung für {label}: {first.text_content()}')
        rows.append((int(parsed.group(1)), attributes(statement), inner(statement)))
    # Keep the case-specific source explanation, teacher edit IDs and inline links.
    note = ''.join(html.tostring(n, encoding='unicode', with_tail=False)
                   for n in block if n.tag not in ('summary', 'svg', 'table'))
    summary = block.find('summary')
    if summary is not None:
        # Retain the original editable legend title (e.g. „Das übe ich“).
        note = f'<strong{attributes(summary)}>{inner(summary)}</strong>'+note
    return profile(rows, note)


def office_page(page):
    # The original office lesson supplies four learning objectives without axis
    # weights. Retain the source list and identify the task-based weights in situ.
    group = re.search(r'<h2\b[^>]*>(?:Am Ende dieser Lernsituation kann ich|[^<]*Kompetenz)[^<]*</h2>\s*<ul\b[^>]*>.*?</ul>', page, re.S)
    if not group:
        raise ValueError('Kompetenzübersicht der Büro-Lernsituation nicht gefunden.')
    goals = html.fragment_fromstring(group.group(), create_parent='div')
    if len(goals.xpath('.//li')) != 4:
        raise ValueError('Die vier ursprünglichen Lernziele der Büro-Lernsituation werden erwartet.')
    head = goals[0]
    extra = (f'<details class="bac-original-goals"><summary{attributes(head)}>{inner(head)}</summary>'
             +html.tostring(goals[1], encoding='unicode', with_tail=False)+'</details>')
    weights = (6, 4, 3, 5, 4)
    statements = (
        'Ich kann für Jan Richter und Emma Fuchs beurteilen, ob die Hamburger Büros zu den Aufgaben in Vertrieb und Verwaltung passen. Ich begründe konkrete Verbesserungen zu Ergonomie, Arbeitsschutz und Nachhaltigkeit.',
        'Ich plane meinen Arbeitsprozess und entscheide eigenverantwortlich, wie ich die Verbesserungsvorschläge ausarbeite.',
        'Ich berücksichtige beim Arbeitsplatzcheck die unterschiedlichen Anforderungen der Mitarbeitenden in Vertrieb und Verwaltung.',
        'Ich untersuche die Arbeitsbedingungen nach Kriterien und leite aus meinen Befunden begründete Maßnahmen ab.',
        'Ich werte den Bürogrundriss und die Informationsgrafiken aus und stelle meine Empfehlungen für die Adressaten verständlich dar.',
    )
    rows = [(v, '', escape(s)) for v, s in zip(weights, statements)]
    note = ('<p>Die Gewichtung beschreibt die Schwerpunkte der Aufgaben auf einer Skala von 1 bis 6. '
            'Für diese Büro-Lernsituation ist sie aus dem Arbeitsplatzcheck, der selbstständigen Planung, '
            'den Anforderungen beider Abteilungen und der Arbeit mit Grundriss und Informationsgrafiken abgeleitet.</p>')
    # The previous h2 and its four editable source goals follow the chart, unchanged.
    return page[:group.start()]+'</section>'+profile(rows, note, extra=extra)+page[group.end():].replace('</section>','',1)


def add_stylesheet(page):
    if SHEET in page:
        return page
    return page.replace('</head>',f'<link rel="stylesheet" href="{SHEET}"></head>',1)


def apply(folder):
    """Return one for a newly converted profile, zero if the profile already exists."""
    root = Path(folder)
    path = root/'index.html'
    index = path.read_text()
    changed = False
    data = root/'data.js'
    if data.is_file() and 'window.LESSON=' in data.read_text():
        raw = data.read_text()
        where = re.search(r'"pages"\s*:\s*\{\s*"index"\s*:\s*',raw)
        if not where:
            raise ValueError(f'Orientierungsseite fehlt in {data}')
        current,n = json.JSONDecoder().raw_decode(raw[where.end():])
        if MARKER not in current:
            encoded = json.dumps(office_page(current),ensure_ascii=False).replace('<','\\u003c')
            data.write_text(raw[:where.end()]+encoded+raw[where.end()+n:])
            changed = True
    elif MARKER not in index:
        updated = re.sub(r'<details\b[^>]*>.*?</details>',from_table,index,flags=re.S|re.I)
        if MARKER not in updated:
            raise ValueError(f'Kein gewichtetes Kompetenzprofil in {path}')
        index,changed=updated,True
    result = add_stylesheet(index)
    if result != path.read_text():
        path.write_text(result)
    dest = root/SHEET
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(Path(__file__).with_name('organisation.css'),dest)
    manifest = root/'imsmanifest.xml'
    if manifest.exists():
        s = manifest.read_text()
        if f'href="{SHEET}"' not in s:
            manifest.write_text(s.replace('</resource>',f'  <file href="{SHEET}" />\n    </resource>',1))
    return int(changed)
