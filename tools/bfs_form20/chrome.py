"""Install the shared school header, phase navigator, workbook bar and footer on BFS learning pages."""
import json
from html import escape
from pathlib import Path
import re
from lxml import html

HERE = Path(__file__).resolve().parent
PHASES = ('index', 'handlungssituation', 'informieren', 'planen', 'entscheiden', 'durchfuehren', 'bewerten', 'reflektieren')
NAV = re.compile(r'<nav\b[^>]*\bclass="navigation"[^>]*>.*?</nav>', re.S)
BRAND = re.compile(r'<header\b[^>]*class="brand-header"[^>]*>.*?</header>', re.S)
FOOT = re.compile(r'<footer\b[^>]*>.*?</footer>', re.S)
TURN = re.compile(r'<nav\b[^>]*class="page-turn"[^>]*>.*?</nav>', re.S)
ORIENTATION = re.compile(r'<label\b[^>]*>\s*<input\b[^>]*data-done="([^"]+)"[^>]*>\s*Erledigt\s*</label>')
EXPORT = re.compile(r'<nav\b[^>]*(?:data-phase-exports|data-office-exports)\b[^>]*>.*?</nav>', re.S)
CONTENT_END = re.compile(r'</section>\s*(?=(?:</main>\s*)?<footer\b)')
INCLUDES = ('assets/form20-chrome-config.js', 'assets/form20-chrome.js', 'assets/form20-chrome.css')


def _write(path, content):
    if not path.is_file() or path.read_text() != content:
        path.write_text(content)


def _template():
    return dict(re.findall(r'<template id="([^"]+)">\s*(.*?)\s*</template>',
                           (HERE / 'chrome.html').read_text(), re.S))


def _orient(key, office=False):
    binding = 'data-save="orientationRead"' if office else 'data-done="' + escape(key) + '"'
    return ('<section class="orientation-completion no-print" data-orientation-completion="" contenteditable="false">'
            f'<label><input type="checkbox" {binding} data-orientation-complete="">Orientierung gelesen</label>'
            '<p class="progress-counter" data-form20-orientation-status="" role="status"></p></section>')


def _office_state(folder):
    # The optional read receipt uses the same SCORM field as the other office checkboxes.
    # Older attempts may omit it. It adds no XP or completion requirement.
    file = folder / 'data.js'
    s = file.read_text()
    m = re.search(r'"index"\s*:\s*', s)
    page, stop = json.JSONDecoder().raw_decode(s, m.end())
    if 'data-orientation-complete' not in page:
        insertion = json.dumps(_orient('', office=True), ensure_ascii=False)[1:-1].replace('<', r'\u003c')
        _write(file, s[:stop - 1] + insertion + s[stop - 1:])
    file = folder / 'assets/bfs-resume.js'
    s = file.read_text()
    if "'orientationRead'" not in s:
        token = "!['grund','plan','paket'"
        if s.count(token) != 1:
            raise ValueError(f'Unsupported office saved-field validator in {file}')
        _write(file, s.replace(token, "!['orientationRead','grund','plan','paket'", 1))
    file = folder / 'app.js'
    s = file.read_text()
    if 'window.BFS_OFFICE_CHROME_STATE' not in s:
        _write(file, s + """
// Completion colors reflect evidence already recorded by the office SCORM.
window.BFS_OFFICE_CHROME_STATE = () => ({
  index: Boolean(state.v.orientationRead),
  handlungssituation: ['case1','case2','case3','case4'].every((key,index) => {
    const right = Array.from(D.pages.handlungssituation.matchAll(/data-right="(\\d+)"/g))[index]?.[1];
    return right !== undefined && String(state.v[key]) === right;
  }),
  informieren: Boolean(state.done),
  planen: Boolean(state.v.plan?.trim()),
  entscheiden: Boolean(state.v.paket && state.v.grund?.trim()),
  durchfuehren: Boolean(state.v.abgabe),
  bewerten: Boolean(state.v.abgabe && ['check0','check1','check2','check3','check4','check5'].every(key => state.v[key])),
  reflektieren: Boolean(state.done)
});
""")


def _navigation(source, nav, phase, office):
    old = NAV.search(source)
    if not old:
        raise ValueError('Missing phase navigation')
    if office:
        nav = re.sub(r'href="([a-z]+)\.html"', r'href="#\1"', nav)
    else:
        nav = nav.replace(f'data-learning-page="{phase}.html"', f'data-learning-page="{phase}.html" aria-current="page"', 1)
    # The terms reader obtains the subject title here; it is not the navigation heading.
    old_title = re.search(r'<span[^>]*class="gb-navcount"[^>]*>(.*?)</span>', old[0], re.S)
    if old_title:
        nav = nav.replace('</strong>', '</strong><span class="gb-navcount" hidden>' + old_title[1] + '</span>', 1)
    return source[:old.start()] + nav + source[old.end():]


def _turn(footer, phase, office, old_buttons):
    if office:
        return ('<nav class="page-turn" data-form20-office-turn="" aria-label="Seitennavigation">'
                + old_buttons.removeprefix('<div class="bottom-nav">').removesuffix('</div>')
                + '<a class="button primary" href="#index" data-form20-end-home="" hidden>Zur Orientierung →</a></nav>')
    old = TURN.search(footer)
    if not old:
        raise ValueError('Missing footer navigation')
    doc = html.fragment_fromstring(old[0])
    anchors = re.findall(r'<a\b[^>]*>.*?</a>', old[0], re.S)
    children = []
    if phase == 'index':
        children.append('<span></span>')
    for i, (node, anchor) in enumerate(zip(doc.xpath('.//a'), anchors, strict=True)):
        href = node.get('href', '')
        if not node.get('data-learning-page') and href.endswith('.html'):
            anchor = anchor.replace('<a ', f'<a data-learning-page="{escape(href, quote=True)}" ', 1)
        if not node.xpath('.//*[@data-edit-text]') and not node.get('data-edit-text'):
            label = None
            if phase == 'index':
                label = 'Weiter zur Handlungssituation →'
            elif i == 0 and not ('begriff' in href.lower() or 'begriff' in node.text_content().lower()):
                label = '← Orientierung' if phase == 'handlungssituation' else '← Zurück'
            elif phase == 'handlungssituation' and href == 'informieren.html':
                label = 'Weiter zu Informieren →'
            if label:
                anchor = anchor[:anchor.index('>') + 1] + label + '</a>'
        children.append(anchor)
    if phase == 'reflektieren' and not any(a.get('href') == 'index.html' for a in doc.xpath('.//a')):
        children.append('<a class="button primary" data-learning-page="index.html" href="index.html">Zur Orientierung →</a>')
    return '<nav class="page-turn" aria-label="Seitennavigation">' + ''.join(children) + '</nav>'


def _footer(source, tmpl, phase, office):
    found = FOOT.search(source)
    if not found:
        raise ValueError('Missing school footer')
    old = found[0]
    buttons = re.search(r'<div class="bottom-nav">.*?</div>', source, re.S) if office else None
    if office and not buttons:
        raise ValueError('Missing office navigation buttons')
    turn = _turn(old, phase, office, buttons[0] if buttons else '')
    old_pdf = html.fragment_fromstring(old).xpath('.//a[@data-document-pdf]/@href')
    old_editor = html.fragment_fromstring(old).xpath('.//a[contains(@class,"bfs-editor-link") or @data-editor-link]/@href')
    if len(old_pdf) != 1 or len(old_editor) != 1:
        raise ValueError('Missing unique original PDF/editor target')
    toolbar = tmpl['utilities'].replace('href="druckansicht.html"', f'href="{escape(old_pdf[0],quote=True)}"')
    toolbar = toolbar.replace('href="lehrkraft.html"', f'href="{escape(old_editor[0],quote=True)}"')
    if office:
        toolbar = toolbar.replace('href="index.html"', 'href="#index"')
    # Preserve the native status message, including LMS errors or a read-only notice.
    runtime = re.search(r'<p\b[^>]*data-runtime-status[^>]*>.*?</p>', old, re.S)
    status = runtime[0] if runtime else ''
    foot = '<footer class="page-footer" data-form20-footer="">' + turn + toolbar + status + '</footer>'
    s = source[:found.start()] + foot + source[found.end():]
    if buttons:
        s = s.replace(buttons[0], '', 1)
    return re.sub(r'(<footer class="page-footer" data-form20-footer="">.*?</footer>)(\s*</main>)',
                  r'\2\1', s, count=1, flags=re.S)


def _workbook(source):
    def adapt(m):
        tag = m[0]
        tag = tag.replace('class="bfs-phase-export', 'data-form20-workbook="" class="tools-bar phase-workbook-import bfs-phase-export', 1)
        tag = re.sub(r'(<a\b(?=[^>]*\bdownload\b)[^>]*)(>)', r'\1 data-share-workbook=""\2', tag)
        return tag.replace('<img src="assets/goodnotes.png" alt="">GoodNotes-Export',
                           '<img class="gn-logo" src="assets/goodnotes.png" alt="Goodnotes">In Goodnotes teilen')
    return EXPORT.sub(adapt, source, count=1)


def _declare(folder):
    manifest = folder / 'imsmanifest.xml'
    s = manifest.read_text()
    missing = [n for n in INCLUDES if not re.search(r'<file\b[^>]*href=["\']' + re.escape(n) + r'["\']', s)]
    if not missing:
        return
    if s.count('</resource>') != 1:
        raise ValueError('Expected one SCORM learning resource')
    _write(manifest, s.replace('</resource>', ''.join(f'<file href="{n}" />\n    ' for n in missing) + '</resource>'))


def apply(folder):
    """Apply after native phase/check routing. Existing content and stable native input IDs survive."""
    folder = Path(folder)
    tmpl = _template()
    office = (folder / 'app.js').exists() and not (folder / 'informieren.html').exists()
    if office:
        _office_state(folder)
    config = {}
    for phase in ('index',) if office else PHASES:
        file = folder / (phase + '.html')
        source = file.read_text()
        if 'data-form20-footer=' not in source:
            source = BRAND.sub(lambda _: tmpl['brand'], source, count=1)
            source = _navigation(source, tmpl['navigation'], phase, office)
            if phase == 'index' and not office:
                key = ORIENTATION.search(source)
                if key:
                    key_id = key[1]
                    source = source[:key.start()] + source[key.end():]
                else:
                    identifier = re.search(r'data-ls-id="([^"]+)"', source)
                    if not identifier:
                        raise ValueError('Missing BFS identifier for optional orientation receipt')
                    key_id = identifier[1] + '-ORIENTIERUNG'
                source, matches = CONTENT_END.subn(lambda m: _orient(key_id) + m[0], source, count=1)
                if matches != 1:
                    raise ValueError(f'Missing orientation end in {file}')
            source = _footer(source, tmpl, phase, office)
            source = _workbook(source)
            source = re.sub(r'(<body\b)', r'\1 data-form20-chrome=""' + (' data-form20-office=""' if office else ''), source, count=1)
            if phase == 'index' and not office:
                source = source.replace('<section class="extra-task">', '<section class="card relevance extra-task">', 1)
            if office and 'class="skip"' not in source:
                source = re.sub(r'(<body\b[^>]*>)', r'\1<a class="skip" href="#page" data-form20-skip="">Zum Inhalt</a>', source, count=1)
            source = source.replace('</head>', '<link rel="stylesheet" href="assets/form20-chrome.css">'
                                    '<script defer src="assets/form20-chrome-config.js"></script>'
                                    '<script defer src="assets/form20-chrome.js"></script></head>', 1)
            _write(file, source)
        if not office and phase == 'planen':
            # Keep the name of the intervening check when refreshing an earlier phase footer.
            source = TURN.sub(lambda m: re.sub(
                r'(<a\b[^>]*href="[^"]*[Bb]egriff[^"]*"[^>]*>)← Zurück(</a>)',
                r'\1← Fachbegriffe-Check\2', m[0]), source, count=1)
            _write(file, source)
        if not office:
            doc = html.fromstring(source)
            config[phase] = {
                'tasks': list(dict.fromkeys(doc.xpath('//input[@data-done]/@data-done') +
                                            doc.xpath('//fieldset[@data-situation-question]/@data-situation-question'))),
                'orientation': doc.xpath('//input[@data-orientation-complete]/@data-done')
            }
    _write(folder/'assets/form20-chrome-config.js', 'window.BFS_FORM20_PHASE_TASKS=' + json.dumps(config, ensure_ascii=False) + ';\n')
    for ext in ('js','css'):
        _write(folder/f'assets/form20-chrome.{ext}', (HERE/f'chrome.{ext}').read_text())
    _declare(folder)
    return len(config) or 1
