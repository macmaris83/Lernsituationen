"""Derive a read-only glossary from reviewed vocabulary sources."""
import json
import re

MARKER = '<!-- Formmaster: Glossar -->'
END = '<!-- /Formmaster: Glossar -->'
ASSETS = ('assets/ls-glossary.css', 'assets/ls-glossary.js', 'assets/ls-glossary-data.js')

def data_for(folder, identifier, authored):
    path = folder / 'assets/fachbegriffscheck-config.js'
    if path.exists():
        source = path.read_text(encoding='utf-8')
        match = re.search(r'window\.RENO_FLASHCARD_CONFIG\s*=\s*', source)
        if not match:
            raise ValueError(f'{identifier}: Fachbegriffscheck hat kein lesbares Datenformat')
        config, _ = json.JSONDecoder().raw_decode(source[match.end():])
        terms = [{
            'term': x['term'],
            'definition': x.get('definition') or x.get('explanation') or '',
            'context': x.get('context') or '',
        } for x in config['terms']]
    else:
        terms = []
    present = {x['term'].strip().casefold() for x in terms}
    terms.extend({'term': term, 'definition': definition, 'context': context[0] if context else ''}
                 for term, definition, *context in authored.get(identifier, [])
                 if term.strip().casefold() not in present)
    unique = {}
    for entry in terms:
        term = entry['term'].strip()
        definition = entry['definition'].strip()
        if not term or not definition:
            raise ValueError(f'{identifier}: Fachbegriff ohne Erklärung')
        clean = {**entry, 'term': term, 'definition': definition}
        if term.casefold() in unique and clean != unique[term.casefold()]:
            raise ValueError(f'{identifier}: widersprüchliche Glossareinträge: {term}')
        unique[term.casefold()] = clean
    if not unique:
        raise ValueError(f'{identifier}: Glossardaten fehlen. Fachbegriffe im Master ergänzen.')
    result = list(unique.values())
    return ('window.LS_GLOSSARY = ' + json.dumps(result, ensure_ascii=False, indent=2) + ';\n').encode()

def is_learner_page(name):
    return name in {'index.html', 'handlungssituation.html', 'informieren.html',
                    'planen.html', 'entscheiden.html', 'durchfuehren.html', 'bewerten.html',
                    'reflektieren.html'} or re.fullmatch(r'm[0-9]+\.html', name)

def decorate_page(html):
    block = (MARKER+'\n<link rel="stylesheet" href="'+ASSETS[0]+'">\n'
             '<script src="'+ASSETS[2]+'" defer></script>\n'
             '<script src="'+ASSETS[1]+'" defer></script>\n'+END+'\n')
    if MARKER in html:
        pattern = re.escape(MARKER) + '.*?' + re.escape(END) + r'\n?'
        if len(re.findall(pattern, html, re.S)) != 1:
            raise ValueError('Mehrdeutige Glossar-Region')
        return re.sub(pattern, lambda _: block, html, flags=re.S)
    if not re.search(r'</body\s*>', html, flags=re.I):
        raise ValueError('Glossar konnte nicht vor </body> eingefügt werden')
    return re.sub(r'</body\s*>', lambda m: block+m[0], html, count=1, flags=re.I)

def decorate_manifest(xml):
    missing = [name for name in ASSETS if not re.search(r'href=["\']'+re.escape(name)+r'["\']', xml)]
    if not missing:
        return xml
    additions = ''.join(f'      <file href="{name}" />\n' for name in missing)
    result, count = re.subn(r'</(?:[A-Za-z_][\w.-]*:)?resource\s*>', lambda m: additions+m[0], xml, count=1)
    if not count:
        raise ValueError('Glossar-Dateien können nicht im SCORM-Manifest eingetragen werden')
    return result
