"""Build the glossary assets for packages with reviewed glossary entries."""

import json
import re

MARKER = '<!-- Formmaster: Glossar -->'
END = '<!-- /Formmaster: Glossar -->'
CSS, SCRIPT, DATA, REFLECTION = ASSETS = ('assets/ls-glossary.css', 'assets/ls-glossary.js', 'assets/ls-glossary-data.js', 'assets/ls-reflection.js')
LEARNER_PAGES = {
    'index.html', 'handlungssituation.html', 'informieren.html', 'planen.html',
    'entscheiden.html', 'durchfuehren.html', 'bewerten.html', 'reflektieren.html',
}


def validate_data(identifier, content):
    prefix = 'window.LS_GLOSSARY = '
    text = content.decode('utf-8').strip()
    if not text.startswith(prefix) or not text.endswith(';'):
        raise ValueError(f'{identifier}: ungültiges Glossarformat')
    entries = json.loads(text[len(prefix):-1])
    if not isinstance(entries, list) or not entries:
        raise ValueError(f'{identifier}: Glossardaten fehlen')
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or any(not isinstance(entry.get(key), str) for key in ('term', 'definition', 'context')):
            raise ValueError(f'{identifier}: ungültiger Glossareintrag')
        term, definition = entry['term'].strip(), entry['definition'].strip()
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-ZÄÖÜ])', definition)
        if not term or len(sentences) < 3 or not definition.endswith(('.', '!', '?')):
            raise ValueError(f'{identifier}: Glossareintrag braucht drei erläuternde Sätze: {term}')
        aliases = entry.get('aliases', [])
        if not isinstance(aliases, list) or any(not isinstance(alias, str) or not alias.strip() for alias in aliases):
            raise ValueError(f'{identifier}: ungültige Alternativbezeichnungen: {term}')
        for name in (term, *aliases):
            key = name.strip().casefold()
            if key in seen:
                raise ValueError(f'{identifier}: doppelter Glossarbegriff oder Alias: {name}')
            seen.add(key)


def is_learner_page(name):
    return name in LEARNER_PAGES or re.fullmatch(r'm[0-9]+\.html', name) is not None


def decorate_page(html, fingerprint, page=None):
    version = '?v=form-' + fingerprint[:16]
    report = f'<script src="{REFLECTION}{version}" defer></script>\n' if page == "reflektieren.html" else ""
    block = (
        f'{MARKER}\n<link rel="stylesheet" href="{CSS}{version}">\n'
        f'<script src="{DATA}{version}" defer></script>\n'
        f'<script src="{SCRIPT}{version}" defer></script>\n{report}{END}\n'
    )
    if MARKER in html:
        pattern = re.escape(MARKER) + '.*?' + re.escape(END) + r'\n?'
        value, count = re.subn(pattern, lambda _: block, html, flags=re.S)
        if count != 1 or html.count(MARKER) != 1:
            raise ValueError('Mehrdeutige Glossar-Region')
        return value
    value, count = re.subn(r'</body\s*>', lambda m: block + m[0], html, count=1, flags=re.I)
    if not count:
        raise ValueError('Glossar konnte nicht vor </body> eingefügt werden')
    return value


def decorate_manifest(xml):
    missing = [name for name in ASSETS if not re.search(r'href=["\']' + re.escape(name) + r'["\']', xml)]
    if not missing:
        return xml
    additions = ''.join(f'      <file href="{name}" />\n' for name in missing)
    result, count = re.subn(r'</(?:[A-Za-z_][\w.-]*:)?resource\s*>', lambda m: additions + m[0], xml, count=1)
    if not count:
        raise ValueError('Glossar-Dateien können nicht im SCORM-Manifest eingetragen werden')
    return result
