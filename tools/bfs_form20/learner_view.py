"""Apply the BFS-dual learner view without changing common SCORM components."""
import json
from pathlib import Path
import re

from lxml import html

HERE = Path(__file__).parent
CASE_ASSET = HERE.parent / 'bfs_bac' / 'case_rows.js'
HIDDEN_MATERIALS = re.compile(r'(?:^|/)(?:fachsicherung|orientierung|materialien)\.html(?:[?#].*)?$', re.I)


def remove_weights(text):
    text = re.sub(r'<small\b[^>]*>\s*Gewichtung\s+\d+\s*/\s*6\s*</small>', '', text)
    text = re.sub(r'<div class="bac-net-note">(?:(?!</div>).)*?\bGewichtung\b(?:(?!</div>).)*?</div>', '', text, flags=re.S)
    text = re.sub(r'<desc id="bac-net-values">.*?</desc>', '', text)
    text = re.sub(r'<polygon data-bac-weights="[^"]*"[^>]*(?:/>|></polygon>)(?:<circle\b[^>]*(?:/>|></circle>))*', '', text)
    return text.replace('aria-labelledby="bac-net-title bac-net-values"', 'aria-labelledby="bac-net-title"')


def strip_case_times(text):
    text = re.sub(r'(<fieldset\b[^>]*\b(?:data-situation-question|data-bfs-office-case)=[^>]+)>',
                  lambda m: re.sub(r' data-task-minutes="[^"]*"', '', m[1]) + '>', text)
    return re.sub(r'<span class="assignment-time"[^>]*>[^<]*</span>', '', text)


def learner_html(text):
    text = re.sub(r'<details\b[^>]*\bdata-bfs-material-menu(?:="[^"]*")?[^>]*>',
                  lambda m: re.sub(r'\sopen(?:="[^"]*")?(?=\s|>)', '', m[0]), text)
    def remove_link(match):
        href = re.search(r'\bhref="([^"]+)"', match[0])
        if href and HIDDEN_MATERIALS.search(href[1]):
            return ''
        return match[0]
    return re.sub(r'<a\b[^>]*>.*?</a>', remove_link, text, flags=re.S)


def regular_choice(folder):
    path = folder / 'assets/runtime.js'
    original = path.read_text()
    if 's.done = [...new Set([...s.done, requirements.choice])];' in original:
        return
    updated = original.replace(
        'if (el.checked && validPath(el.value)) session.change(s => { s.path = el.value; });',
        '''if (el.checked && validPath(el.value)) session.change(s => {
      s.path = el.value;
      if (requirements.choice) s.done = [...new Set([...s.done, requirements.choice])];
    });''')
    updated = updated.replace(
        'if (!el.value.trim()) s.done = s.done.filter(id => id !== el.dataset.response);',
        'if (!el.value.trim() && el.dataset.response !== requirements.choice) s.done = s.done.filter(id => id !== el.dataset.response);')
    marker = '  doneBoxes.forEach(el => el.addEventListener(\'change\', () => {\n'
    updated = updated.replace(marker, '''  const choiceMark = doneBoxes.find(el => el.dataset.done === requirements.choice);
  if (choiceMark) {
    choiceMark.setAttribute('aria-readonly', 'true');
    choiceMark.addEventListener('click', event => event.preventDefault());
  }
''' + marker + '    if (el === choiceMark) return;\n')
    # Existing learners can resume after choosing with an earlier release.
    marker = '  const requirements = window.GB_REQUIREMENTS || {common: []};'
    updated = updated.replace(marker, marker + '''
  const savedChoice = session.read();
  if (requirements.choice && validPath(savedChoice.path) && !savedChoice.done.includes(requirements.choice)) {
    session.change(s => { s.done.push(requirements.choice); });
  }
''')
    assert updated != original and 's.done = [...new Set([...s.done, requirements.choice])];' in updated, path
    path.write_text(updated)


def office_view(folder):
    data = folder / 'data.js'
    prefix, value = data.read_text().split('=', 1)
    lesson = json.loads(value.rstrip('; \r\n'))
    for phase, markup in lesson['pages'].items():
        if phase == 'index': markup = remove_weights(markup)
        if phase == 'handlungssituation': markup = strip_case_times(markup)
        lesson['pages'][phase] = learner_html(markup)
    data.write_text(prefix + '=' + json.dumps(lesson,ensure_ascii=False,separators=(',',':')) + ';\n')
    app = folder / 'app.js'
    source = app.read_text()
    source = source.replace("get: phase => Boolean(state.done || state.v['task_'+phase]),",
                            "get: phase => Boolean(state.done || (phase==='entscheiden' ? ['A','B','C'].includes(state.v.paket) : state.v['task_'+phase])),")
    source = source.replace("!state.v.paket||!state.v.grund?.trim())missing.push('Lernpaket und Begründung')", "!state.v.paket)missing.push('Lernpaket')")
    source = source.replace("entscheiden: Boolean(state.v.paket && state.v.grund?.trim()),", "entscheiden: ['A','B','C'].includes(state.v.paket),")
    app.write_text(source)


def apply(folder):
    assets = folder / 'assets'
    office = (folder/'app.js').exists()
    rows = assets/'bac-case-rows.js'
    rows.write_bytes(CASE_ASSET.read_bytes())
    points = assets/'points-ui.js'
    text = points.read_text().replace('const target = focus ||', "const target = focus?.querySelector('.focus-toolbar') || focus ||")
    points.write_text(text)
    if office:
        office_view(folder)
    else:
        regular_choice(folder)
    for page in [*folder.glob('*.html'), *folder.glob('material/*.html')]:
        if page.name in ('lehrkraft.html', 'materialien.html'):
            continue
        content = page.read_text()
        updated = content if page.name == 'druckansicht.html' else learner_html(content)
        if page.name in ('index.html','druckansicht.html'):
            updated = remove_weights(updated)
        if page.name == 'handlungssituation.html':
            updated = strip_case_times(updated)
        if page.name == 'druckansicht.html' and 'form20-task-focus.js' not in updated:
            updated = updated.replace('</head>', '<link rel="stylesheet" href="assets/form20-task-focus.css"><script defer src="assets/form20-task-focus.js"></script></head>', 1)
        if content != updated:
            page.write_text(updated)
