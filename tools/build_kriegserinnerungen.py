#!/usr/bin/env python3
"""Build the new Geschichte LS on the checked-in BRC 2.0 runtime.

Content is authored separately in kriegserinnerungen_content.json. This builder
does not download sources or inherit any donor lesson text, tasks or progress.
It deliberately preserves the shared Formmaster assets. PDF generation is a
separate step; --refresh-manifest includes those files after they are written.
"""
from __future__ import annotations

import argparse
import hashlib
import html as stdhtml
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

from lxml import html

ROOT = Path(__file__).resolve().parents[1]
DONOR = ROOT / "Fachbereiche/BRC/LG01/LS03"
DEST = ROOT / "Fachbereiche/Geschichte/Kriegserinnerungen/Lernpaket"
SOURCE = ROOT / "tools/kriegserinnerungen_content.json"
LS_ID = "GESCHICHTE-KRIEGSERINNERUNGEN"
STORAGE_VERSION = "2026-12-07.1"
REVISION_REPORT = ROOT / "tools/fixtures/kriegserinnerungen-content-revision-2.1.json"
REVISION_BEFORE_COMMIT = "90f4883480a138fb60f43d9ab6cfa171ad352f93"
REVISION_BEFORE_META_SHA256 = "9f10d1de7404fb0a5de0e584f1f08f4ffd5d821d7e71d218ae64ba1b0891692e"
PHASES = ["informieren", "planen", "entscheiden", "durchfuehren", "bewerten", "reflektieren"]
NAMES = dict(zip(PHASES, ["Informieren", "Planen", "Entscheiden", "Durchführen", "Bewerten", "Reflektieren"]))
FULL_PDF = "pdf/Kriegserinnerungen_Gesamtdruck_A4.pdf"
WORKBOOK = "pdf/GoodNotes_Kriegserinnerungen_W1.pdf"


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def package_version(content):
    value = str(content.get('version', '2.0'))
    if not re.fullmatch(r'\d+\.\d+(?:\.\d+)?', value):
        raise ValueError('Package version must be a numeric dotted version.')
    return value


def content_revision(content):
    # Keep the learner's storage identity stable; isolate obsolete editor
    # overrides and cache entries when the public content version changes.
    version = package_version(content)
    return STORAGE_VERSION + ('-v' + version if version != '2.0' else '')


def stamp_version(source, content):
    return re.sub(r'(<small\b[^>]*data-package-version[^>]*>).*?(</small>)',
                  lambda match: match[1] + 'Version ' + package_version(content) + match[2],
                  source, flags=re.S)


def esc(value):
    return stdhtml.escape(str(value), quote=True)


def hash_js(text):
    """The native progress-core FNV-1a hash operates on UTF-16 code units."""
    value = 2166136261
    raw = text.encode("utf-16-le")
    for pos in range(0, len(raw), 2):
        value = ((value ^ int.from_bytes(raw[pos:pos + 2], "little")) * 16777619) & 0xFFFFFFFF
    return f"{value:08x}"


def text_content(fragment):
    root = html.fragment_fromstring(fragment, create_parent="div")
    for el in root.xpath('.//*[contains(concat(" ",normalize-space(@class)," "), " assignment-time ")][@data-time-ui]'):
        el.drop_tree()
    # Browser textContent does not insert separators between adjacent elements.
    return re.sub(r"\s+", " ", root.text_content()).strip()


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def inner(source):
    start = source.index('<div class="lesson-content">') + len('<div class="lesson-content">')
    end = source.index('</div></main>', start)
    return source[start:end]


def replace_content(source, fragment):
    old = inner(source)
    return source.replace('<div class="lesson-content">' + old + '</div></main>',
                          '<div class="lesson-content">' + fragment + '</div></main>', 1)


def svg(paths):
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">' + paths + '</svg>'


CLOCK = svg('<circle cx="12" cy="12" r="9"></circle><path d="M12 6v6l4 2"></path>')
PERSON = '<circle cx="12" cy="6" r="3"></circle><path d="M5 22v-4a7 7 0 0 1 14 0v4"></path>'
PAIR = '<circle cx="8" cy="7" r="3"></circle><path d="M2 21v-3a6 6 0 0 1 12 0v3M16 4a3 3 0 0 1 0 6m1 4a5 5 0 0 1 5 5v2"></path>'
GROUP = '<circle cx="12" cy="5" r="3"></circle><circle cx="4" cy="9" r="2"></circle><circle cx="20" cy="9" r="2"></circle><path d="M6 22v-5a6 6 0 0 1 12 0v5M1 21v-6a3 3 0 0 1 4-3M23 21v-6a3 3 0 0 0-4-3"></path>'
WORKFORMS = {
    "single": ("individual", "Einzelarbeit", PERSON),
    "pair": ("pair", "Partnerarbeit", PAIR),
    "group": ("group", "Gruppenarbeit", GROUP),
    "expert": ("expert-group", "Expertengruppe", GROUP),
    "peer": ("pair", "Partnerfeedback", PAIR),
    "class": ("group", "Plenum", GROUP),
}


def hero(title, content):
    return ('<section class="card hero"><div class="eyebrow">Geschichte · ' + esc(content["title"]) +
            '</div><h1>' + esc(title) + '</h1></section>')


def material_menu(materials):
    links = ''.join('<a class="material-link" href="' + m["id"].lower() + '.html"><b>' +
                    esc(m["id"]) + '</b><span> · ' + esc(m["title"]) + '</span></a>' for m in materials)
    return ('<section class="card phase-materials material-access" aria-label="Materialzugriff">'
            '<h2>Materialzugriff</h2><nav class="material-grid" aria-label="Materialien">' + links + '</nav></section>')


def radar(content):
    labels = [c["label"] for c in content["competencies"]]
    weights = [c["weight"] for c in content["competencies"]]
    center, radius = (350, 215), 155

    def point(index, scale=1):
        theta = -math.pi / 2 + index * 2 * math.pi / 5
        return center[0] + math.cos(theta) * radius * scale, center[1] + math.sin(theta) * radius * scale

    def points(scales):
        return ' '.join(f'{x:.2f},{y:.2f}' for x, y in (point(i, s) for i, s in enumerate(scales)))

    result = '<section class="weight-radar"><svg viewBox="0 0 700 435" role="img" aria-label="Kompetenznetz und Gewichtung"><title>' + esc(content["title"]) + ' · BBS 1 Aurich</title>'
    for level in range(1, 7):
        result += '<polygon points="' + points([level / 6] * 5) + '" fill="none" stroke="#c8dce7"></polygon>'
    for index, label in enumerate(labels):
        x, y = point(index)
        tx, ty = point(index, 1.26)
        result += f'<line x1="350" y1="215" x2="{x:.2f}" y2="{y:.2f}" stroke="#d2e3ea"></line>'
        result += f'<text x="{tx:.2f}" y="{ty:.2f}" text-anchor="middle" dominant-baseline="middle" fill="#173a63" font-size="15">{esc(label)}</text>'
    result += '<polygon points="' + points([w / 6 for w in weights]) + '" fill="#afca0b" fill-opacity=".27" stroke="#009bd9" stroke-width="2.5"></polygon></svg></section>'
    return result


def orientation(content):
    picture = '<figure class="story-photo" data-media-key="orientation"></figure>'
    cards = ''.join('<article class="card"><h3><strong>' + esc(c["label"]) + '</strong></h3><p>' + esc(c["statement"]) + '</p></article>' for c in content["competencies"])
    return ('<section class="card relevance"><h1>' + esc(content["title"]) + '</h1><p class="lead">' +
            esc(content["subtitle"]) + '</p>' + picture + content["orientation_html"] + '</section>' +
            '<section class="card priority-section"><h2>Kompetenzprofil</h2>' + radar(content) +
            '<div class="competence-cards orientation-competencies">' + cards + '</div></section>')


ORIENTATION_COMPLETION = ('<section class="orientation-completion no-print" data-orientation-completion="" contenteditable="false">'
                          '<label><input type="checkbox" data-orientation-complete="" disabled>Orientierung gelesen</label>'
                          '<p class="progress-counter" data-progress-status="" role="status"></p></section>')


def situation(content):
    picture = '<figure class="story-photo" data-media-key="situation"></figure>'
    result = hero("Handlungssituation", content) + material_menu(content["materials"])
    result += '<section class="card situation-prose">' + picture + content["situation_html"] + '</section>'
    result += '<section class="card quiz-check" data-situation-quiz=""><h2>Kurz prüfen · Handlungssituation</h2><p>Prüfen Sie, ob der Auftrag klar ist. Wählen Sie jeweils eine Antwort und prüfen Sie Ihre Auswahl.</p>'
    for index, q in enumerate(content["quiz"], 1):
        result += '<details><summary>' + str(index) + '. ' + esc(q["title"]) + '<span data-quiz-marker=""></span></summary><div data-quiz-question="' + esc(q["id"]) + '"><p>' + esc(q["question"]) + '</p>'
        for option in q["options"]:
            result += '<label><input type="radio" name="' + esc(q["id"]) + '" value="' + esc(option["value"]) + '"><span>' + esc(option["label"]) + '</span></label>'
        result += '<div class="quiz-actions"><button data-quiz-submit="">Antwort prüfen</button><button data-quiz-reset="">Auswahl löschen</button></div><p class="quiz-feedback" data-quiz-feedback="" hidden role="status"></p></div></details>'
    result += '<p class="quiz-progress" data-quiz-progress="" role="status" aria-live="polite"></p><script type="application/json">' + compact(content["quiz"]).replace('</', '<\\/') + '</script></section>'
    return result


def task_html(task, slug, local_number, global_number, materials):
    task_id = str(PHASES.index(slug)) + ':1:' + str(local_number)
    workform = task.get("workform", "single")
    kind, label, icon = WORKFORMS.get(workform, ("individual", workform, PERSON))
    minutes = task["minutes"]
    body = task["text_html"]
    # Native focus previews use the first command paragraph.
    body = re.sub(r'<p(?=\s|>)', '<p class="assignment-command"', body, count=1) if not re.search(r'<p\s[^>]*class=', body) else body
    if task.get("materials"):
        by_id = {m["id"].upper(): m for m in materials}
        links = []
        for mid in task["materials"]:
            material = by_id[mid.upper()]
            links.append('<a href="' + material["id"].lower() + '.html">' + esc(material["id"]) + ' · ' + esc(material["title"]) + '</a>')
        body += '<p class="assignment-note"><strong>Material:</strong> ' + ' · '.join(links) + '</p>'
    if task.get("help_html"):
        body += '<details class="assignment-note task-help"><summary>Hilfe bei Bedarf</summary>' + task["help_html"] + '</details>'
    if slug == 'reflektieren' and local_number == 1:
        body += '<p class="assignment-note"><a href="#kompetenzcheck">Zum Kompetenzcheck auf dieser Seite</a></p>'
    signature = hash_js(text_content(body))
    body += '<span class="assignment-time" data-time-ui="true" data-minutes="' + esc(minutes) + '">' + CLOCK + ' ca. ' + esc(f'{minutes:g}'.replace('.', ',')) + ' Minuten</span>'
    result = '<article class="assignment-frame" data-task-number="' + str(global_number) + '" data-goodnotes-task="true" data-task-id="' + task_id + '" data-task-stable-id="' + task_id + '" data-task-signature="' + signature + '" data-workform-label="' + esc(label) + '" data-task-minutes="' + esc(minutes) + '">'
    result += '<span class="assignment-number" aria-label="Aufgabe ' + str(global_number) + '">' + str(global_number) + '</span><button type="button" class="assignment-goodnotes-button" data-share-workbook="" aria-label="Arbeitsheft dieser Phase in GoodNotes importieren"><img class="assignment-goodnotes" src="assets/goodnotes.png" alt="GoodNotes"></button>'
    result += '<span class="assignment-social" data-workform="' + esc(kind) + '" title="' + esc(label) + '">' + svg(icon) + '<small>' + esc(label) + '</small></span><div class="assignment-body">' + body + '</div>'
    result += '<label class="task-completion no-print" data-completion-label="" contenteditable="false"><input type="checkbox" data-task-complete="" data-task-id="' + task_id + '" aria-label="Aufgabe ' + str(global_number) + ' als erledigt markieren" disabled><span class="sr-only">Aufgabe erledigt</span></label></article>'
    return result, task_id, signature


def make_shell(page, fragment, title, content):
    donor_page = page if (DONOR / page).exists() else 'm1.html'
    source = (DONOR / donor_page).read_text()
    source = replace_content(source, fragment)
    source = source.replace('data-page="' + donor_page + '"', 'data-page="' + page + '"')
    source = source.replace('data-ls-id="BRC-LG01-LS03"', 'data-ls-id="' + LS_ID + '"')
    source = source.replace('data-form-version="1.8.5"', 'data-form-version="1.8.8"')
    source = re.sub(r'<title>.*?</title>', '<title>' + esc(title + ' · ' + content["title"]) + '</title>', source, count=1, flags=re.S)
    source = re.sub(r'href="pdf/[^"\n]*Gesamt[^"\n]*\.pdf"', 'href="' + FULL_PDF + '"', source, flags=re.I)
    # Scope domain substitutions to the shell after replacing all lesson text.
    source = source.replace('Einen Business-Plan erstellen', esc(content["title"]))
    source = source.replace('BRC · LG01 · LS03', 'Geschichte')
    source = source.replace('BRC-LG01-LS03', LS_ID)
    source = source.replace('Überprüfen</strong>', 'Bewerten</strong>')
    source = source.replace('<span>Überprüfen</span>', '<span>Bewerten</span>')
    source = source.replace('W1 · Stark geführt', 'Tradiert')
    source = source.replace('lg01-bilder-aufgaben-20261014', content_revision(content))
    source = source.replace('</head>', '<link rel="stylesheet" href="assets/kriegserinnerungen.css?v=' + content_revision(content) + '"></head>')
    source = stamp_version(source, content)
    # Keep a canonical material page's previous/next arrows out of other materials.
    if re.fullmatch(r'm\d+\.html', page):
        source = re.sub(r'<nav class="page-turn".*?</nav>', '<nav class="page-turn" aria-label="Seitennavigation"><a class="page-prev" href="informieren.html">← Informieren</a></nav>', source, count=1, flags=re.S)
    return source


def refresh_manifest():
    ns = 'http://www.imsproject.org/xsd/imscp_rootv1p1p2'
    adlcp = 'http://www.adlnet.org/xsd/adlcp_rootv1p2'
    ET.register_namespace('', ns)
    ET.register_namespace('adlcp', adlcp)
    tree = ET.parse(DEST / 'imsmanifest.xml')
    resource = tree.find('.//{' + ns + '}resource')
    for child in list(resource):
        if child.tag == '{' + ns + '}file':
            resource.remove(child)
    for path in sorted(DEST.rglob('*')):
        if path.is_file() and path.name != 'imsmanifest.xml':
            ET.SubElement(resource, '{' + ns + '}file', {'href': path.relative_to(DEST).as_posix()})
    tree.write(DEST / 'imsmanifest.xml', encoding='utf-8', xml_declaration=True)


def validate(content):
    package_version(content)
    for name in ['title', 'subtitle', 'orientation_html', 'situation_html', 'teacher_html', 'rubric_html']:
        if not isinstance(content.get(name), str) or not content[name].strip():
            raise ValueError(f'Missing authored content: {name}')
    for name in ['orientation_html', 'situation_html']:
        fragment = html.fragment_fromstring(content[name], create_parent='div')
        if fragment.xpath('.//h1|.//figure[@data-media-key]|.//*[contains(concat(" ",normalize-space(@class)," "), " card ")]'):
            raise ValueError(name + ' must contain only the authored prose; title, image and card are generated once.')
    if [p['slug'] for p in content['phases']] != PHASES:
        raise ValueError('Provide the six working phases in their action-cycle order.')
    if len(content['competencies']) != 5:
        raise ValueError('Exactly five competency descriptions are required.')
    expected = ['Fachkompetenz', 'Personalkompetenz', 'Sozialkompetenz', 'Methodenkompetenz', 'Medienkompetenz']
    if [c['label'] for c in content['competencies']] != expected:
        raise ValueError('Competencies must use the five standard labels in standard order.')
    for c in content['competencies']:
        if not c['id'].startswith(LS_ID + '-') or not 1 <= c['weight'] <= 6 or not c['statement'].startswith('Ich '):
            raise ValueError('Competency IDs, weights or first-person statements are invalid.')
    materials = content['materials']
    if not materials or len({m['id'].lower() for m in materials}) != len(materials):
        raise ValueError('Unique materials are required.')
    for m in materials:
        if not re.fullmatch(r'M[1-9]\d*', m['id']) or not m['html'].strip():
            raise ValueError('Material IDs must be M1…Mn and contain authored content.')
    valid_ids = {m['id'].upper() for m in materials}
    for phase in content['phases']:
        if not 1 <= len(phase['tasks']) <= 2:
            raise ValueError('This new, concise LS has one or two tasks per working phase.')
        if 'material_access' in phase:
            access = phase['material_access']
            if not isinstance(access, list) or not access or len(set(access)) != len(access) or any(mid not in valid_ids for mid in access):
                raise ValueError('A phase material menu requires unique, existing material IDs.')
        for task in phase['tasks']:
            if not task['text_html'].strip() or not isinstance(task['minutes'], (int, float)) or task['minutes'] <= 0:
                raise ValueError('Tasks require their authored instruction and positive orientation time.')
            if any(mid.upper() not in valid_ids for mid in task.get('materials', [])):
                raise ValueError('Task refers to an unknown material ID.')
            if 'material_access' in phase and any(mid.upper() not in phase['material_access'] for mid in task.get('materials', [])):
                raise ValueError('A phase material menu must include its task materials.')
    if not content['quiz'] or len({q['id'] for q in content['quiz']}) != len(content['quiz']):
        raise ValueError('Meaningful, uniquely identified situation checks are required.')
    for q in content['quiz']:
        values = [o['value'] for o in q['options']]
        if len(set(values)) != len(values) or q['correct'] not in values:
            raise ValueError('Situation check has inconsistent options/correct answer.')


def record_content_revision(content, meta):
    """Record an explicit, auditable 2.0 → 2.1 content change, not a grouping.

    This is opt-in. Ordinary builds must not silently update the preservation
    record. The original metadata is pinned independently of Git checkout depth.
    """
    if package_version(content) != '2.1':
        raise ValueError('This revision record is scoped to Kriegserinnerungen 2.1.')
    if REVISION_REPORT.exists():
        before = json.loads(REVISION_REPORT.read_text())['beforeMeta']
    else:
        path = (DEST / 'progress-meta.js').relative_to(ROOT).as_posix()
        source = subprocess.check_output(['git', 'show', REVISION_BEFORE_COMMIT + ':' + path], cwd=ROOT, text=True)
        before = json.loads(source.split('=', 1)[1].rstrip(';\n'))
    canonical = json.dumps(before, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    if hashlib.sha256(canonical).hexdigest() != REVISION_BEFORE_META_SHA256:
        raise ValueError('The original 2.0 metadata does not match the pinned release.')
    if list(before['tasks']) != list(meta['tasks']):
        raise ValueError('This content revision must preserve all seven task IDs.')
    changed = [key for key, task in before['tasks'].items() if task['signature'] != meta['tasks'][key]['signature']]
    report = {
        'schemaVersion': 1, 'id': LS_ID, 'beforeCommit': REVISION_BEFORE_COMMIT,
        'beforeVersion': '2.0', 'afterVersion': '2.1', 'storageVersion': STORAGE_VERSION,
        'reason': 'Im Westen nichts Neues (Edward Berger, 2022) wird zum zentralen Lerngegenstand; der Roman flankiert die Filmanalyse. Geänderte Aufgaben und Einstiegschecks müssen neu bearbeitet werden.',
        'beforeMeta': before, 'afterMeta': meta, 'changedTasks': changed,
    }
    write(REVISION_REPORT, json.dumps(report, ensure_ascii=False, indent=2) + '\n')


def build(content, record_revision=False):
    validate(content)
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / 'assets').mkdir(exist_ok=True)
    (DEST / 'pdf').mkdir(exist_ok=True)
    if package_version(content) != '2.0':
        source_text = compact(content)
        for name in ['vladslo.jpg', 'douaumont.jpg']:
            relative = 'assets/media/' + name
            if relative not in source_text:
                (DEST / relative).unlink(missing_ok=True)
    # Only root assets are generic. Donor images and PDFs are lesson content.
    for asset in (DONOR / 'assets').iterdir():
        if asset.is_file():
            shutil.copyfile(asset, DEST / 'assets' / asset.name)
    for name in ['runtime.js', 'teacher.js', 'lg01.js']:
        target = DEST / 'assets' / name
        source = target.read_text().replace("'BioCasa'", "'Kriegserinnerungen'")
        source = source.replace("'biocasa:'", "'geschichte:'")
        source = source.replace('BioCasa_${D.id}_Stufe${cfg.mode}_Bearbeitet_SCORM.zip', '${D.id}_Bearbeitet_SCORM.zip')
        write(target, source)
    # This package uses the donor's 100-XP allocation without a term test.
    # Keep the explanatory text consistent with the shared scoring core.
    target = DEST / 'assets/situation.js'
    write(target, target.read_text().replace('Arbeitsaufträge: 25 XP · Handlungssituation: 15 XP',
                                           'Arbeitsaufträge: 62,5 XP · Handlungssituation: 37,5 XP'))
    # The donor's old orientation migration is lesson content, outside all
    # shared Formmaster regions, and must not enter this new package.
    target = DEST / 'assets/progress-core.js'
    source = target.read_text()
    source = re.sub(r'function orientationText\(e\)\{.*?\}\nfunction availableModes',
                    'function orientationText(e){return text(e);}\nfunction availableModes', source, count=1, flags=re.S)
    write(target, source)
    write(DEST / 'assets/kriegserinnerungen.css', '''/* Content-specific source and evidence presentation; shared Formmaster unchanged. */
.krieg-material .source-metadata{font-size:.92em;color:#3d5667;border-left:3px solid #009bd9;padding:.6rem 1rem;background:#f0f7fa}
.krieg-material blockquote{margin:1.25rem 0;padding:1rem 1.4rem;border-left:4px solid #afca0b;background:#f7faf1}
.krieg-material .source-note{font-size:.92em;color:#435969}
.krieg-material h2,.krieg-material h3{break-after:avoid}
.krieg-material table{width:100%;border-collapse:collapse}
.krieg-material th,.krieg-material td{padding:.65rem;vertical-align:top;border:1px solid #c8dce7}
.krieg-material th{background:#edf5f9;text-align:left}
.krieg-material figure{margin:1rem 0}.krieg-material img{max-width:100%;height:auto}
.task-help>summary{cursor:pointer;font-weight:650}.task-help{margin:.65rem 0}
/* Keep the overview's complete instruction easy to open. Redundant material
   links and optional help remain available inside the native task focus. */
.task-original-preview>.assignment-note{display:none}
.phase-introduction p:last-child{margin-bottom:0}
.story-photo:empty{display:none}
@media print{.krieg-material blockquote{break-inside:avoid}.task-help{display:block}.task-help>summary{font-weight:bold}}
''')
    pages = {}
    page_titles = {'index.html': 'Orientierung', 'handlungssituation.html': 'Handlungssituation'}
    index = orientation(content)
    orientation_signature = hash_js(text_content(index))
    pages['index.html'] = index + ORIENTATION_COMPLETION
    pages['handlungssituation.html'] = situation(content)
    tasks_meta = {}
    global_number = 0
    for phase in content['phases']:
        slug = phase['slug']
        by_id = {material['id']: material for material in content['materials']}
        menu_materials = [by_id[mid] for mid in phase['material_access']] if 'material_access' in phase else content['materials']
        result = hero(NAMES[slug], content) + material_menu(menu_materials)
        if phase.get('intro_html'):
            result += '<section class="card phase-introduction">' + phase['intro_html'] + '</section>'
        result += '<section class="task-card phase-mode" data-mode-panel="1" data-phase="' + slug + '"><h2 class="phase-mode-title">Tradiert</h2><div class="task-text">'
        for local_number, task in enumerate(phase['tasks'], 1):
            global_number += 1
            card, task_id, signature = task_html(task, slug, local_number, global_number, content['materials'])
            result += card
            tasks_meta[task_id] = {'phase': slug, 'mode': 1, 'signature': signature}
        result += '</div></section>'
        if phase.get('outro_html'):
            result += '<section class="card phase-result">' + phase['outro_html'] + '</section>'
        if slug == 'bewerten':
            result += '<section class="card assessment-rubric"><h2>Kriterien für das Handlungsergebnis</h2>' + content['rubric_html'] + '</section>'
        if slug == 'reflektieren':
            result += '<div id="kompetenzcheck" data-assessment-widget=""></div>'
        pages[slug + '.html'] = result
        page_titles[slug + '.html'] = NAMES[slug]
    for material in content['materials']:
        page = material['id'].lower() + '.html'
        page_titles[page] = material['id'] + ' · ' + material['title']
        # Native Materialvorlagen chrome surrounds, but never changes, the
        # authored document. Method/product sheets use OneNote; historical
        # source selections use a document reader, without invented controls.
        view = material.get('surface', 'onenote' if material['id'] in ['M1', 'M6'] else 'acrobat')
        if view not in ['onenote', 'acrobat', 'outlook', 'teams', 'sap']:
            raise ValueError('Unknown native material surface: ' + view)
        app_name = {'onenote': 'OneNote', 'acrobat': 'Adobe Acrobat Reader', 'outlook': 'Outlook', 'teams': 'Microsoft Teams', 'sap': 'SAP S/4HANA'}[view]
        kind = 'Methodenkarte / Arbeitsblatt' if view == 'onenote' else 'Historische Quellen und Einordnung'
        paper = material['html']
        if material['id'] == 'M1' and content.get('glossary_html'):
            paper += '<section class="material-glossary"><h2>Begriffe zum Nachschlagen</h2>' + content['glossary_html'] + '</section>'
        document = '<div class="source-document"><div class="app ' + view + '" data-material-view="' + view + '"><div class="viewerbar"><strong>' + app_name + '</strong><span class="file">' + esc(page_titles[page]) + '</span><span class="grow"></span></div><div class="subbar"><span class="material-kind">' + kind + '</span></div><section class="canvas"><article class="paper krieg-material" data-material-id="' + esc(material['id']) + '">' + paper + '</article></section></div></div>'
        pages[page] = hero(page_titles[page], content) + material_menu(content['materials']) + document
    print_order = list(pages)
    pages['erwartungshorizont.html'] = hero('Erwartungshorizont und Lehrkräftehinweise', content) + '<section class="card krieg-material">' + content['teacher_html'] + '</section><section class="card assessment-rubric"><h2>Bewertungsraster</h2>' + content['rubric_html'] + '</section>'
    page_titles['erwartungshorizont.html'] = 'Erwartungshorizont und Lehrkräftehinweise'
    data = {
        'id': LS_ID, 'title': content['title'], 'version': STORAGE_VERSION,
        'priorityStatement': content.get('priority_statement', content['competencies'][0]['statement']),
        'competencies': content['competencies'], 'pages': pages, 'pageTitles': page_titles,
        'printOrder': print_order, 'workbook': WORKBOOK, 'workbooks': {'1': WORKBOOK},
        'phases': {p['slug']: {
            'name': NAMES[p['slug']], 'sentence': text_content(p.get('intro_html', '')),
            'metadata': {}, 'modes': {'1': {'label': 'Tradiert',
                'markdown': '\n\n'.join(text_content(t['text_html']) for t in p['tasks'])}}
        } for p in content['phases']},
        'phaseBudgets': {p['slug']: sum(t['minutes'] for t in p['tasks']) for p in content['phases']},
        'sourceTaskCounts': {p['slug']: {'1': len(p['tasks'])} for p in content['phases']},
    }
    meta = {
        'id': LS_ID, 'legacyTaskDictionaries': [],
        'competencies': [{'id': c['id'], 'label': c['label']} for c in content['competencies']],
        'tasks': tasks_meta,
        'quiz': [{'id': q['id'], 'correct': q['correct'], 'options': [o['value'] for o in q['options']]} for q in content['quiz']],
        'quizSignature': hash_js(compact(content['quiz'])), 'orientationSignature': orientation_signature,
        'migration': None,
        'resumePages': [page for page in pages if page != 'erwartungshorizont.html'],
        'legacyOrientationSignatures': [],
    }
    write(DEST / 'lesson-data.js', 'window.SOZPAED=' + compact(data) + ';\n')
    write(DEST / 'progress-meta.js', 'window.SOZ_PROGRESS_META=' + compact(meta) + ';\n')
    cfg = {'mode': 1, 'allowStudentMode': False, 'singleLearningPath': True, 'learningPaths': {'1': {'label': 'Tradiert'}},
           'moodle': {}, 'media': {}, 'overrides': {}, 'packageRevision': LS_ID + '-' + content_revision(content),
           'pinHash': 1509442, 'packageVersion': package_version(content), 'formVersion': '1.8.8'}
    write(DEST / 'mode-config.js', 'window.SOZ_CONFIG=' + compact(cfg) + ';\n')
    write(DEST / 'Konfiguration.json', json.dumps(cfg, ensure_ascii=False, indent=2) + '\n')
    media = {'slots': {slot: {'label': 'Orientierung' if slot == 'orientation' else 'Handlungssituation', 'src': '', 'alt': content['title']} for slot in ['orientation', 'situation']}}
    for slot in ['orientation', 'situation']:
        value = content.get('media', {}).get(slot) or content.get(slot + '_image')
        if value:
            if isinstance(value, str):
                value = {'src': value, 'alt': content['title']}
            if not value['src'].startswith('assets/'):
                raise ValueError('Media slots must reference an authored local assets/ file.')
            media['slots'][slot] = {**media['slots'][slot], **value}
    write(DEST / 'media-map.json', json.dumps(media, ensure_ascii=False, indent=2) + '\n')
    write(DEST / 'media-map.js', 'window.SOZ_MEDIA=' + compact(media) + ';\n')
    for page, fragment in pages.items():
        write(DEST / page, make_shell(page, fragment, page_titles[page], content))
    teacher = inner((DONOR / 'lehrkraft.html').read_text())
    teacher = teacher.replace('BRC · LG01 · LS03 · Einen Business-Plan erstellen', 'Geschichte · ' + esc(content['title']))
    teacher = teacher.replace('Unterstützungsstufe<select', 'Lernweg<select').replace('W1 · Stark geführt', 'Tradiert')
    teacher = teacher.replace('Aufgabentexte für alle Stufen bleiben im Editor enthalten; die Vorschau zeigt nur die ausgewählte Stufe. Die vorab erzeugte PDF enthält die ursprüngliche Stufe 1. Für Änderungen die aktuelle Druckansicht nutzen.', 'Dieses Paket enthält einen Lernweg. Nach Änderungen verwenden Sie die aktuelle Druckansicht; die vorab erstellten PDFs werden nicht automatisch neu erzeugt.')
    write(DEST / 'lehrkraft.html', make_shell('lehrkraft.html', teacher, 'Lehrkraftbereich', content))
    printing = hero('Druckansicht', content) + '<div class="card no-print"><button data-print="">Aktuelle Fassung drucken / als PDF speichern</button></div><div data-print-content=""></div>'
    write(DEST / 'druckansicht.html', make_shell('druckansicht.html', printing, 'Druckansicht', content))
    wrapper = (DONOR / 'scorm.html').read_text().replace('Einen Business-Plan erstellen', esc(content['title'])).replace('BRC-LG01-LS03', LS_ID)
    write(DEST / 'scorm.html', stamp_version(wrapper, content))
    version = {'version': package_version(content), 'formVersion': '1.8.8', 'updated': '2026-12-07',
               'changes': content.get('changes', 'Lernsituation Kriegserinnerungen auf Basis BRC 2.0: ein tradierter Lernweg, acht Phasen, kurze Aufträge, Materialien, Rückmeldung und SCORM-Fortschritt.'),
               'formSourceSha256': json.loads((DONOR / 'Paketversion.json').read_text())['formSourceSha256']}
    write(DEST / 'Paketversion.json', json.dumps(version, ensure_ascii=False, indent=2) + '\n')
    manifest = (DONOR / 'imsmanifest.xml').read_text().replace('BRC_LG01_LS03_SCORM_REIHE', 'GESCHICHTE_KRIEGSERINNERUNGEN_SCORM').replace('Einen Business-Plan erstellen', esc(content['title']))
    write(DEST / 'imsmanifest.xml', manifest)
    refresh_manifest()
    if record_revision:
        record_content_revision(content, meta)
    print(f'Built {DEST.relative_to(ROOT)}: {len(pages)} content pages, {global_number} tasks, {len(content["quiz"])} situation checks.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--content', type=Path, default=SOURCE)
    parser.add_argument('--refresh-manifest', action='store_true')
    parser.add_argument('--record-content-revision', action='store_true', help='Record the explicit, pinned 2.0 → 2.1 content revision after building.')
    args = parser.parse_args()
    if args.refresh_manifest:
        refresh_manifest()
        print('SCORM manifest refreshed.')
    else:
        build(json.loads(args.content.read_text(encoding='utf-8')), record_revision=args.record_content_revision)


if __name__ == '__main__':
    main()
