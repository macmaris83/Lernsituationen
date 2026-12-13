"""Validate the existing situation quizzes, or add the missing quiz to the office SPA."""
from html import escape
import json
from pathlib import Path
import re

from lxml import html

HERE = Path(__file__).resolve().parent
DYNAMIC = 'data-bfs-office-case'
STATIC = 'data-situation-question'
PAGE = re.compile(r'"handlungssituation"\s*:\s*')
CASE_KEYS = tuple(f'case{i}' for i in range(1, 5))


def _situation(raw):
    match = PAGE.search(raw)
    if not match:
        raise ValueError('Office data.js has no situation page')
    text, end = json.JSONDecoder().raw_decode(raw, match.end())
    return text, match.end(), end


def _office_block():
    questions = json.loads((HERE / 'situation_data.json').read_text())
    rows = []
    for number, question in enumerate(questions, 1):
        name = CASE_KEYS[number - 1]
        editor_key = f'index.html#handlungssituation::situation-{number}'
        rows.append(
            f'<fieldset class="bfs-mc" {DYNAMIC}="{name}" data-edit-check="{editor_key}" '
            f'data-right="{question["right"]}" data-explain="{escape(question["feedback"], quote=True)}">'
            f'<legend data-edit-text="{editor_key}-q">{escape(question["q"])}</legend>'
        )
        for i, option in enumerate(question['o']):
            rows.append(
                f'<label class="option bfs-mc-option"><input type="radio" name="{name}" value="{i}">'
                f'<span data-edit-text="{editor_key}-a{i}">{escape(option)}</span></label>'
            )
        rows.append('<p class="quiz-feedback" data-situation-feedback aria-live="polite"></p></fieldset>')
    return ('<section class="card bfs-office-case-questions" aria-labelledby="bfs-office-case-title">'
            '<h2 id="bfs-office-case-title">Kurz prüfen · Handlungssituation</h2>'
            + ''.join(rows) + '</section>')


def _only_replace(text, old, new):
    if new in text:
        return text
    if text.count(old) != 1:
        raise ValueError(f'Unsupported office runtime; expected one occurrence of {old!r}')
    return text.replace(old, new, 1)


def audit(folder):
    """Return the count. Fail if a group is inaccessible, duplicated or has a broken key."""
    folder = Path(folder)
    page = folder / 'handlungssituation.html'
    if page.exists():
        doc = html.fromstring(page.read_bytes())
        attribute = STATIC
    else:
        markup, _, _ = _situation((folder / 'data.js').read_text())
        doc = html.fragment_fromstring(markup, create_parent='div')
        attribute = DYNAMIC
    fields = doc.xpath(f'//fieldset[@{attribute}]')
    names = set()
    if len(fields) not in (3, 4):
        raise ValueError(f'{folder}: expected 3 or 4 case questions; found {len(fields)}')
    for field in fields:
        label = field.findtext('legend')
        choices = field.xpath('./label[input[@type="radio"]]')
        answer_texts = [label.text_content().strip() for label in choices]
        values = [label.find('input').get('value') for label in choices]
        group = {label.find('input').get('name') for label in choices}
        key = field.get(attribute)
        feedback = field.xpath('./*[@data-situation-feedback and (@aria-live="polite" or @role="status")]')
        if (not label or not label.strip() or len(choices) < 2 or not all(answer_texts)
                or len(set(answer_texts)) != len(choices) or len(set(values)) != len(choices)
                or group != {key} or key in names or not feedback or field.get('data-right') not in values):
            raise ValueError(f'{folder}: invalid case question {key}')
        names.add(key)
    return len(fields)


def apply(folder):
    """Keep valid multipage checks intact. Install the four office questions idempotently."""
    folder = Path(folder)
    if (folder / 'handlungssituation.html').exists():
        return audit(folder)
    data_file = folder / 'data.js'
    raw = data_file.read_text()
    markup, start, end = _situation(raw)
    app_path = folder / 'app.js'
    resume_path = folder / 'assets/bfs-resume.js'
    app = app_path.read_text()
    resume = resume_path.read_text()
    if 'BFS_GLOBAL_BIKE_BUERO_SCORM12' not in app:
        raise ValueError(f'{folder}: unsupported one-page lesson')
    if DYNAMIC not in markup:
        # Insert after the original story, before any glossary check appended by a sibling adapter.
        closing = markup.index('</section>') + len('</section>')
        addition = _office_block()
        # Splice only the new bytes into the JSON string. Preserve existing sources and escapes.
        original_json_string = raw[start:end]
        insert_offset = original_json_string.index('>', original_json_string.index('/section>')) + 1
        if json.loads(original_json_string[:insert_offset] + '"') != markup[:closing]:
            raise ValueError('Unsupported encoding of the office situation page')
        fragment = json.dumps(addition, ensure_ascii=False)[1:-1].replace('<', r'\u003c')
        raw = raw[:start + insert_offset] + fragment + raw[start + insert_offset:]
    patched_app = _only_replace(app, 'bind();quiz(0);', 'bind();bindOfficeCaseQuestions();quiz(0);')
    if 'function bindOfficeCaseQuestions()' not in patched_app:
        patched_app += '\n' + (HERE / 'situation.js').read_text()
    new_keys = ','.join(f"'{key}'" for key in CASE_KEYS)
    patched_resume = _only_replace(resume, "'check4','check5'].includes(k)",
                                   f"'check4','check5',{new_keys}].includes(k)")
    if data_file.read_text() != raw:
        data_file.write_text(raw)
    if app != patched_app:
        app_path.write_text(patched_app)
    if resume != patched_resume:
        resume_path.write_text(patched_resume)
    return audit(folder)
