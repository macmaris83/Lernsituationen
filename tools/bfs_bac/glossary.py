"""Install contextual glossary lenses while retaining the existing glossary and editor IDs."""
from pathlib import Path
from lxml import etree, html
import json
import re
import os
from collections import Counter
from urllib.parse import unquote, urlsplit, urlencode

HERE = Path(__file__).resolve().parent
PAGES = {'index','handlungssituation','informieren','planen','entscheiden','durchfuehren','bewerten','reflektieren','begriffstraining'}
ADDITIONAL = ('bac-glossary.css','bac-glossary.js')
CONTENT = HERE/'glossary_content.json'


def put(path, raw):
    if not path.exists() or path.read_text() != raw:
        path.write_text(raw)


def expand_entries(folder, entries):
    """Update learner-facing definitions while retaining deep links and editor targets."""
    folder=Path(folder)
    source=folder/'ls-glossar.html'
    document=html.document_fromstring(source.read_text())
    empty=document.xpath('//*[@data-glossary-empty]')
    if empty:
        empty[0].text='Öffne einen verlinkten Begriff in der Lernsituation oder im Lernmaterial.'
    cards=document.xpath('//*[@data-glossary-deck]/section[@id]')
    expected={card.get('id') for card in cards}
    if not expected or len(cards)!=len(expected) or expected!=set(entries):
        raise ValueError(f'{source}: fehlende oder unbekannte Begriffe: {sorted(expected ^ set(entries))}')
    for card in cards:
        slug=card.get('id')
        details=entries[slug]
        explanation=details['explanation'].strip()
        sample=details['example'].strip()
        if not explanation or not sample:
            raise ValueError(f'{source}: Erklärung oder Beispiel fehlt für {slug}')
        definition=card.find('p')
        definition.text=explanation
        example=card.find('./div[@class="glossary-example"]')
        if example is None:
            old=card.findall('p')[1]
            example=etree.Element('div',{'class':'glossary-example'})
            definition.addnext(example)
            etree.SubElement(example,'strong').text='Beispiel'
            if old.find('a') is not None:
                # Material links and their original context must still agree.
                old.set('class','glossary-material-example')
                label=old.find('strong')
                if label is not None and label.text=='Beispiel.' and not label.get('data-edit-text'):
                    label.text='Im Material.'
                etree.SubElement(example,'p',{'data-edit-text':f'ls-glossar.html::example-{slug}'})
            else:
                example.append(old)
        example.find('p').text=sample
    head=document.find('head')
    stylesheet=f'assets/{ADDITIONAL[0]}'
    if head.find(f'./link[@href="{stylesheet}"]') is None:
        etree.SubElement(head,'link',{'rel':'stylesheet','href':stylesheet})
    put(source,html.tostring(document,encoding='unicode',doctype='<!doctype html>')+'\n')
    put(folder/stylesheet,(HERE/'glossary.css').read_text())


def fix_study_links(raw):
    # The old standalone trade check had keyed entries but no source anchor.
    i=0
    def fix(match):
        nonlocal i
        i+=1
        tag=match.group(0)
        href=match.group(1)
        a='bac-fachbegriff-'+str(i)
        link='ls-glossar.html?'+urlencode({'from':'begriffstraining.html#'+a})+'#'+href
        return tag.replace('href="ls-glossar.html#'+href+'"','id="'+a+'" href="'+link+'"')
    return re.sub(r'<a\b[^>]*href="ls-glossar\.html#([^"]+)"[^>]*>',fix,raw)


def apply(folder):
    folder=Path(folder)
    glossary=folder/'ls-glossar.html'
    raw=glossary.read_text()
    office=not (folder/'handlungssituation.html').exists()
    if office and 'id="raumakustik"' not in raw:
        marker='</section></div></main>'
        assert raw.count(marker)==1
        extra=('<section class="glossary-entry" id="raumakustik" aria-labelledby="glossary-heading-raumakustik">'
               '<h2 id="glossary-heading-raumakustik" tabindex="-1" data-edit-text="ls-glossar.html::raumakustik-1">Raumakustik</h2>'
               '<p data-edit-text="ls-glossar.html::raumakustik-2">Raumakustik beschreibt, wie sich Schall in einem Raum ausbreitet und wie stark er zurückgeworfen oder gedämpft wird.</p>'
               '<p data-edit-text="ls-glossar.html::raumakustik-3">Im gemeinsamen Büro können schallabsorbierende Flächen und ein eigener Bereich für Telefonate die Rechnungsprüfung erleichtern.</p></section>')
        raw=raw.replace(marker,'</section>'+extra+'</div></main>')
        put(glossary,raw)
    if CONTENT.exists():
        from paths import _key
        entries=json.loads(CONTENT.read_text()).get(_key(folder))
        if entries is not None:
            expand_entries(folder,entries)
            raw=glossary.read_text()
    terms=[(e.get('id'),e.xpath('string(h2)').strip()) for e in html.fromstring(raw).xpath('//*[@data-glossary-deck]/section[h2][@id]')]
    assert terms and all(name for slug,name in terms)
    put(folder/'assets'/ADDITIONAL[0],(HERE/'glossary.css').read_text())
    js=(HERE/'glossary.js').read_text().replace('__TERMS__',json.dumps(terms,ensure_ascii=False))
    put(folder/'assets'/ADDITIONAL[1],js)
    for f in sorted(folder.rglob('*.html')):
        rel=f.relative_to(folder).as_posix()
        if f.name=='materialien.html':
            raw=f.read_text()
            raw=re.sub(r'<article><h3><a href="ls-glossar.html">Glossar zu dieser Lernsituation</a></h3></article>','',raw)
            put(f,raw);continue
        if f.stem not in PAGES and not rel.startswith('material/'):continue
        raw=f.read_text()
        if f.name=='begriffstraining.html':
            raw=fix_study_links(raw)
            hint='Lies bei Bedarf im Glossar nach. Die Links an den Fragen führen direkt zum passenden Begriff.'
            original=('<details class="extra-task"><summary>Fachbegriffe und Regeln nachschlagen</summary>'
                      f'<p>{hint}</p><a href="ls-glossar.html">Fachbegriffe der Lernsituation</a></details>')
            preserved=('<details class="extra-task" open><summary>Fachbegriffe und Regeln nachschlagen</summary>'
                       f'<p>{hint}</p><span>Fachbegriffe der Lernsituation</span></details>')
            if original in raw:
                raw=raw.replace(original,preserved,1)
            elif hint not in raw and re.search(r'data-card-id="BFSDUAL-LF06-LS0[1-8]-B01"',raw):
                anchor='<div class="quiz" id="check">'
                if raw.count(anchor)!=1:raise ValueError('Cannot restore original glossary guidance')
                raw=raw.replace(anchor,preserved+anchor,1)

        prefix=os.path.relpath(folder/'assets', f.parent).replace(os.sep,'/')
        style=f'<link rel="stylesheet" href="{prefix}/bac-glossary.css">'
        script=f'<script src="{prefix}/bac-glossary.js" defer></script>'
        if raw.count(style)>1:
            raw=raw.replace(style,'')
        if style not in raw:
            raw=raw.replace('</head>',style+'</head>',1)
        if script not in raw:
            # Several legacy material fragments have an implicit body and finish with </head></html>.
            end='</body>' if '</body>' in raw else '</head>'
            if end not in raw:
                raw+=script
            else:
                raw=raw.replace(end,script+end,1)
        put(f,raw)
    mf=folder/'imsmanifest.xml';raw=mf.read_text()
    for f in ADDITIONAL:
        if f'href="assets/{f}"' not in raw:
            raw=raw.replace('</resource>',f'<file href="assets/{f}"/>\n    </resource>',1)
    put(mf,raw)
    return len(terms)
