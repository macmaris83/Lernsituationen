"""Case-specific independent product checks and the separate Moodle feedback handoff.

review_steps(folder, code) returns four (heading, instruction, original material href)
triples for the chosen package. evidence(folder, code) gives the companion instruction
for Durchführen. The same data feeds browser, PDF and GoodNotes output.
"""
from functools import lru_cache
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
CODES = "ABC"
ARTICLE = re.compile(r"<article\b[^>]*>.*?</article>", re.S)
TASK_MINUTES = re.compile(r'<span\b[^>]*class="assignment-time"')
COMMON = re.compile(r'"common"\s*:\s*\[([^\]]*)\]')
REVIEW_BLOCK = re.compile(r'<div class="bac-review" data-bac-review=""[^>]*>.*?</div>', re.S)
EVIDENCE_BLOCK = re.compile(r'<p data-bac-evidence="[ABC]"[^>]*>.*?</p>', re.S)
OFFICE = "LF06/Buero/LS09"


@lru_cache(maxsize=1)
def _data():
    return json.loads((HERE / "paths_data.json").read_text())


def _key(folder):
    folder = Path(folder)
    # Package IDs keep the source and an unpacked/renamed SCORM artifact equivalent.
    if (folder / "assets/requirements.js").is_file():
        script = (folder / "assets/requirements.js").read_text()
        match = re.search(r'GB_PACKAGE_ID\s*=\s*"BFSDUAL-(LF\d+)-(LS\d+[AB]?)"', script)
        if match:
            return "/".join(match.groups())
    if (folder / "app.js").is_file() and "BFS_GLOBAL_BIKE_BUERO_SCORM12" in (folder / "app.js").read_text():
        return OFFICE
    for key in _data():
        if folder.as_posix().endswith(key):
            return key
    raise ValueError(f"Unknown BFS learning situation: {folder}")


def review_steps(folder, code):
    case = _data()[_key(folder)]
    ways = case["paths"][code]["actions"]
    return [(check["title"], check["task"] + " " + action, check["source"])
            for check, action in zip(case["checks"], ways, strict=True)]


def evidence(folder, code):
    return _data()[_key(folder)]["paths"][code]["evidence"]


def _evidence(folder, code):
    page = 'index.html#durchfuehren' if _key(folder) == OFFICE else 'durchfuehren.html'
    return (f'<p data-bac-evidence="{code}" data-assessment-widget=""><strong>Für die spätere Prüfung des Ergebnisses</strong> · '
            f'<span data-edit-text="{page}::bac-{code}-evidence">{escape(evidence(folder, code))}</span></p>')


def _review(folder, *, office=False):
    blocks = ['<div class="bac-review" data-bac-review="" data-assessment-widget="">']
    phase = '#entscheiden' if office else 'entscheiden.html'
    page = 'index.html#bewerten' if office else 'bewerten.html'
    blocks.append(f'<p data-bac-review-choice="">Für die vier Prüfschritte zuerst in <a href="{phase}">Entscheiden</a> ein Lernpaket wählen.</p>')
    for code in CODES:
        blocks.extend([f'<section data-bac-review-path="{code}" data-path="{code}" hidden>',
                       f'<h4>Lernpaket {code} · Das Arbeitsergebnis selbst prüfen</h4>',
                       '<p>Vier kurze Proben am eigenen Produkt durchführen. Für den Peer-Check eine Fundstelle und die daraus abgeleitete Änderung oder begründete Bestätigung bereithalten.</p><ol>'])
        for i, (title, action, href) in enumerate(review_steps(folder, code), 1):
            target = urlsplit(href)
            material = parse_qs(target.query).get('bfsMaterial', [Path(target.path).stem.upper()])[0]
            key = f'{page}::bac-{code}-{i}'
            blocks.append(f'<li data-bac-step=""><strong data-edit-text="{key}-title">{escape(title)}</strong>'
                          f'<p><span data-edit-text="{key}-task">{escape(action)}</span> '
                          f'<a href="{escape(href, quote=True)}" data-edit-link="{key}-material">Material {escape(material)}</a></p></li>')
        blocks.append('</ol></section>')
    return ''.join(blocks) + '</div>'


def _before_minutes(markup, content):
    where = TASK_MINUTES.search(markup)
    if not where:
        raise ValueError("Missing assignment time in the authored task")
    return markup[:where.start()] + content + markup[where.start():]


def _write(file, original, changed):
    if changed != original:
        file.write_text(changed)


def _phase_files(folder):
    through_file = folder / 'durchfuehren.html'
    through = through_file.read_text()
    found = set()
    def add_evidence(match):
        article = match.group()
        code = re.search(r'\bdata-path="([ABC])"', article.split('>', 1)[0])
        if not code:
            return article
        key = code.group(1)
        if key in found:
            raise ValueError(f"Duplicate Durchführen path {key} in {folder}")
        found.add(key)
        content = _evidence(folder, key)
        if EVIDENCE_BLOCK.search(article):
            return EVIDENCE_BLOCK.sub(lambda _: content, article, count=1)
        return _before_minutes(article, content)
    updated = ARTICLE.sub(add_evidence, through)
    if found != set(CODES):
        raise ValueError(f"Missing individual Durchführen path in {folder}")
    _write(through_file, through, updated)

    review_file = folder / 'bewerten.html'
    review = review_file.read_text()
    if REVIEW_BLOCK.search(review):
        updated = REVIEW_BLOCK.sub(lambda _: _review(folder), review, count=1)
        _write(review_file, review, _style(updated))
    else:
        first = next((m for m in ARTICLE.finditer(review) if 'data-task-id=' in m.group().split('>', 1)[0]), None)
        if first is None:
            raise ValueError(f"Missing peer-check task in {folder}")
        updated = review[:first.start()] + _before_minutes(first.group(), _review(folder)) + review[first.end():]
        # The master hides inactive data-path elements and respects the original persisted choice.
        updated = _style(updated)
        _write(review_file, review, updated)

    end_file = folder / 'reflektieren.html'
    end = end_file.read_text()
    feedback = [m for m in ARTICLE.finditer(end)
                if any(key in m.group().split('>', 1)[0] for key in ('data-task-id=', 'data-bac-retired-task='))]
    if len(feedback) != 1 or 'data-edit-moodle="feedback"' not in end:
        raise ValueError(f"Expected a single Moodle-feedback instruction in {folder}")
    pattern = re.compile(r'data-(?:task-id|bac-retired-task)="([^"]+)"')
    key = pattern.search(feedback[0].group()).group(1)
    if 'data-bac-feedback' not in feedback[0].group():
        original = feedback[0].group()
        # Retain editable teaching text, task duration and established Moodle override slot.
        passive = re.sub(r'<label\b[^>]*data-completion-label[^>]*>.*?</label>', '', original, flags=re.S)
        if passive == original:
            raise ValueError(f"Unsupported feedback checkbox in {folder}")
        passive = re.sub(r'<span\b[^>]*class="assignment-number"[^>]*>.*?</span>', '', passive, count=1, flags=re.S)
        passive = re.sub(r'<article\b[^>]*>', f'<article class="card bfs-feedback-instructions" data-bac-feedback="" data-bac-retired-task="{key}">', passive, count=1)
        updated = end[:feedback[0].start()] + passive + end[feedback[0].end():]
        updated = updated.replace('class="assignment-body"', 'class="bfs-feedback-instruction-body"', 1)
        _write(end_file, end, updated)

    requirements_file = folder / 'assets/requirements.js'
    requirements = requirements_file.read_text()
    match = COMMON.search(requirements)
    ids = json.loads('[' + match.group(1) + ']')
    if key in ids:
        ids.remove(key)
        updated = requirements[:match.start(1)] + json.dumps(ids)[1:-1] + requirements[match.end(1):]
        _write(requirements_file, requirements, updated)
    # Feedback is a separate Moodle activity. Neither opening it nor visiting this page certifies submission.
    runtime_file = folder / 'assets/runtime.js'
    runtime = runtime_file.read_text()
    updated = runtime.replace('Setze die Häkchen bei deinen erledigten Pflichtaufgaben. ${total - checked} noch offen.',
                              'Für den Lernpaketabschluss sind noch Pflichtaufgaben aus den vorherigen Phasen offen: ${total - checked}.')
    _write(runtime_file, runtime, updated)


STYLE = ('<style data-bac-review-style>'
         '.bac-review:has([data-bac-review-path]:not([hidden]))>[data-bac-review-choice]{display:none}'
         '.bac-review [data-bac-step]+[data-bac-step]{margin-top:.65rem}'
         '.bac-review [data-bac-step]>p{margin:.15rem 0 .4rem}'
         '</style>')


def _style(source):
    if 'data-bac-review-style' in source:
        return source
    if source.count('</head>') != 1:
        raise ValueError("Expected one document head")
    return source.replace('</head>', STYLE + '</head>', 1)


def _office_files(folder):
    data_file = folder / 'data.js'
    raw = data_file.read_text()
    start = raw.index('{')
    decoder = json.JSONDecoder()
    data, _ = decoder.raw_decode(raw, start)
    pages = data['pages']
    changes = {'pages': {}, 'materials': {}}
    if REVIEW_BLOCK.search(pages['bewerten']):
        changes['pages']['bewerten'] = REVIEW_BLOCK.sub(lambda _: _review(folder, office=True), pages['bewerten'], count=1)
    else:
        heading = re.search(r'<h2\b[^>]*>.*?</h2>', pages['bewerten'], flags=re.S)
        if heading is None:
            raise ValueError("Missing office review heading")
        original = pages['bewerten']
        changes['pages']['bewerten'] = original[:heading.end()] + _review(folder, office=True) + original[heading.end():]
    for code in CODES:
        original = data['materials'][code]
        content = _evidence(folder, code)
        changes['materials'][code] = (EVIDENCE_BLOCK.sub(lambda _: content, original, count=1)
                                      if EVIDENCE_BLOCK.search(original) else original + content)
    end = pages['reflektieren']
    if 'data-bac-feedback' not in end:
        if 'data-edit-moodle="feedback"' not in end or end.count('data-save="feedback"') != 1:
            raise ValueError("Expected the office Moodle feedback slot and original checkbox")
        end = re.sub(r'<label\b[^>]*>\s*<input\b[^>]*data-save="feedback"[^>]*>.*?</label>', '', end, count=1, flags=re.S)
        changes['pages']['reflektieren'] = end.replace('<section class="card">', '<section class="card" data-bac-feedback="">', 1)
    # Splice only changed string values. Keep source/editor escapes and sibling adapters intact.
    patches = []
    for group, fields in changes.items():
        group_start = re.search(r'"' + group + r'"\s*:\s*', raw).end()
        _, group_stop = decoder.raw_decode(raw, group_start)
        fragment = raw[group_start:group_stop]
        for field, value in fields.items():
            if data[group][field] == value:
                continue
            match = re.search(r'(?<!\\)"' + field + r'"\s*:\s*', fragment)
            field_start = group_start + match.end()
            previous, field_stop = decoder.raw_decode(raw, field_start)
            if previous != data[group][field]:
                raise ValueError(f"Ambiguous office data field {group}.{field}")
            patches.append((field_start, field_stop, json.dumps(value, ensure_ascii=False).replace('<', r'\u003c')))
    updated = raw
    for first, last, replacement in sorted(patches, reverse=True):
        updated = updated[:first] + replacement + updated[last:]
    _write(data_file, raw, updated)

    app_file = folder / 'app.js'
    app = app_file.read_text()
    patched = app
    if 'data-bac-review-path' not in patched:
        # render() calls the editor and then the normal state binder. Select from the same persisted choice.
        token = 'if(page===\'durchfuehren\'){let k=state.v.paket;'
        if patched.count(token) != 1:
            raise ValueError("Unknown office rendering entry")
        patched = patched.replace(token, "if(page==='bewerten'){document.querySelectorAll('[data-bac-review-path]').forEach(panel=>{panel.hidden=panel.dataset.bacReviewPath!==state.v.paket;});}"+token)
    patched = patched.replace("if(!state.v.feedback)missing.push('Feedback');", "")
    before = "'check4','check5','abgabe','feedback'].filter(k=>state.v[k]).length"
    if before in patched:
        if 'Boolean(state.v.paket)))/9' not in patched:
            raise ValueError("Unknown office XP weight for feedback")
        patched = patched.replace(before, "'check4','check5','abgabe'].filter(k=>state.v[k]).length")
        patched = patched.replace('Boolean(state.v.paket)))/9', 'Boolean(state.v.paket)))/8')
    _write(app_file, app, patched)
    index = folder / 'index.html'
    original = index.read_text()
    _write(index, original, _style(original))


def apply(folder):
    """Apply to one extracted lesson; authored content, grading keys and peer review keep their identity."""
    folder = Path(folder)
    key = _key(folder)
    if key == OFFICE:
        _office_files(folder)
    else:
        _phase_files(folder)
    return key
