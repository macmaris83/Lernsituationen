"""Install the 1.8.5 checkpoint between Informieren and Planen."""
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
CHECK = 'begriffstraining.html'
ASSETS = ('assets/bfs-terms-position.css', 'assets/bfs-terms-position.js', 'assets/bfs-terms-position-data.js')
MANIFEST = 'imsmanifest.xml'


def update(path, text):
    if not path.is_file() or path.read_text() != text:
        path.write_text(text)


def regular(folder):
    case=folder/'handlungssituation.html'
    text=re.sub(r'<div\b(?=[^>]*\bclass="bfs-term-entry")(?=[^>]*\bid="fachbegriffscheck")[^>]*>\s*<a\b[^>]*>.*?</a>\s*</div>','',case.read_text(),flags=re.S)
    update(case,text)
    for name,old,new,title in [
        ('informieren','planen.html',CHECK,'Weiter zum Fachbegriffe-Check →'),
        ('planen','informieren.html',CHECK,'← Fachbegriffe-Check')]:
        page=folder/(name+'.html')
        def change(group):
            region=group[0]
            options=re.escape(old)+'|'+re.escape(new)
            anchors=list(re.finditer(r'<a\b[^>]*>.*?</a>',region,flags=re.S))
            # The master rewrites the adjacent link labels. On a subsequent
            # install both the old target and an already migrated href are valid.
            if not anchors:
                return region
            index=-1 if name=='informieren' else 0
            anchor=anchors[index]
            finding=re.search(r'\bhref="(?:'+options+r')"',anchor[0])
            if not finding:
                return region
            start=anchor[0].split('>',1)[0]+'>'
            link=re.sub(r'\bhref="[^"]+"',f'href="{new}"',start,count=1)+title+'</a>'
            return region[:anchor.start()]+link+region[anchor.end():]
        raw=re.sub(r'<(?:div|nav)\b[^>]*class="[^"]*\bpage-turn\b[^"]*"[^>]*>.*?</(?:div|nav)>',change,page.read_text(),flags=re.S)
        if CHECK not in raw or title not in raw:
            raise ValueError(f'Phasenübergang nicht gefunden: {page}')
        update(page,raw)
    q=folder/CHECK
    text=q.read_text().replace('href="handlungssituation.html#fachbegriffscheck">← Handlungssituation','href="informieren.html">← Informieren').replace('href="informieren.html">Zum Informieren →','href="planen.html">Weiter zu Planen →').replace('href="handlungssituation.html#fachbegriffscheck">Zurück zur Handlungssituation','href="informieren.html">Zurück zu Informieren').replace('href="informieren.html">Weiter zu Informieren','href="planen.html">Weiter zu Planen')
    update(q,text)
    config=folder/'assets/bfs-xp-config.js'
    text=config.read_text()
    mark=re.search(r'window\.BFS_LF06_PHASES\s*=\s*',text)
    phases=None
    if mark:
        old,end=json.JSONDecoder().raw_decode(text[mark.end():])
        phases={}
        for name,value in old.items():
            if name!=CHECK:phases[name]=value
            if name=='informieren.html':phases[CHECK]=old[CHECK]
        if list(old)!=list(phases):
            update(config,text[:mark.end()]+json.dumps(phases,ensure_ascii=False)+text[mark.end()+end:])
    mark=re.search(r'window\.BFS_XP\s*=\s*',text)
    terms=json.JSONDecoder().raw_decode(text[mark.end():])[0]['terms']
    return {'terms':terms,'phases':phases}


def office(folder):
    src=folder/'data.js'
    data=json.loads(src.read_text().split('=',1)[1].strip().rstrip(';'))
    pages=data['pages']
    if 'fachbegriffscheck' not in pages:
        pattern=r'<details\b[^>]*class="bfs-term-entry"[^>]*><summary\b.*?</summary>(<section\b[^>]*>.*?<div id="quiz0"></div></section>)</details>'
        match=re.search(pattern,pages['handlungssituation'],flags=re.S)
        if not match:raise ValueError(f'Büro: Quelle für quiz0 fehlt in {src}')
        pages['fachbegriffscheck']=match[1]
        pages['handlungssituation']=pages['handlungssituation'][:match.start()]+pages['handlungssituation'][match.end():]
        update(src,'window.LESSON='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')
    app=folder/'app.js'
    text=app.read_text()
    if 'const checkRoute=' not in text:
        text=text.replace('const D=window.LESSON,', "const checkRoute='fachbegriffscheck';\nconst D=window.LESSON,")
        text=text.replace("page=ids.includes(location.hash.slice(1))?", "page=(location.hash.slice(1)===checkRoute || ids.includes(location.hash.slice(1)))?")
        text=text.replace("if(!state.seen.includes(page)&&!readonly)", "if(ids.includes(page)&&!state.seen.includes(page)&&!readonly)")
        text=text.replace("if(ids.includes(loc))location.hash=loc","if(loc===checkRoute || ids.includes(loc))location.hash=loc")
        text=text.replace("$('#prev').onclick=()=>location.hash=ids[ids.indexOf(page)-1]", "$('#prev').onclick=()=>location.hash=page==='planen'?checkRoute:page===checkRoute?'informieren':ids[ids.indexOf(page)-1]")
        text=text.replace("$('#next').onclick=()=>location.hash=ids[ids.indexOf(page)+1]", "$('#next').onclick=()=>location.hash=page==='informieren'?checkRoute:page===checkRoute?'planen':ids[ids.indexOf(page)+1]")
        text=text.replace("+'#handlungssituation'", "+'#fachbegriffscheck'")
        pos=text.index('function render(){')
        # This reader returns a progress summary; the existing quiz alone writes q0.
        text=text[:pos]+"""window.BFS_OFFICE_TERM_STATUS=()=>({
  completed:state.done, answers:D.quiz0.map((q,i)=>state.q0.a?.[i]?.[0] ?? null),
  right:D.quiz0.map(q=>q.k[0])
});
"""+text[pos:]
    update(app,text)
    return {'terms':[{'answer':item['k'][0]} for item in data['quiz0']],'office':True}


def adapt_renderer(folder):
    adapter=folder/'assets/form20.js'
    text=adapter.read_text().replace("getReturnPage:() => 'handlungssituation.html',", """getReturnPage:() => window.BFS_TERM_ROUTE.origin(),
      validateReturnPage:page => window.BFS_TERM_ROUTE.allowed(page),""")
    text=text.replace("      navigate(page) {\n        const next", "      navigate(page) {\n        if(window.BFS_TERM_ROUTE)return window.BFS_TERM_ROUTE.navigate(page);\n        const next")
    # Reuse the native office source, mount the complete check as its own screen.
    text=text.replace("if (office) source.after(root);","if (office) {document.body.dataset.bfsOfficeCheck='';source.after(root);}")
    update(adapter,text)
    renderer=folder/'assets/form20-check.js'
    text=renderer.read_text()
    if 'PACKAGE?.validateReturnPage' not in text:
        text=text.replace('    const candidate = PACKAGE?.getReturnPage?.() || PACKAGE?.returnPage;', '''    const candidate = PACKAGE?.getReturnPage?.() || PACKAGE?.returnPage;
    if(PACKAGE?.validateReturnPage?.(candidate))return candidate;''')
    text=text.replace("case 'continue': navigateToLearningPage('informieren.html');", "case 'continue': navigateToLearningPage('planen.html');")
    text=text.replace("button('end', 'Zur Auswertung', 'b-secondary b-btn-ghost')", "button('skip-check', 'Fachbegriffscheck überspringen', 'b-primary b-btn-primary bfs-skip-check')")
    text=text.replace("button('leave-practice', state.practiceReturn?.stage === 'plan' ? `Zurück zu ${stations[state.practiceReturn.phaseIndex][0]}` : 'Zurück zur Auswertung', 'b-secondary b-btn-ghost')", "button('skip-check', 'Fachbegriffscheck überspringen', 'b-primary b-btn-primary bfs-skip-check')")
    text=text.replace("button('continue', 'Weiter zu Informieren →'", "button('continue', 'Weiter zu Planen →'")
    update(renderer,text)


def apply(folder):
    folder=Path(folder)
    manifest=folder/MANIFEST
    tree=ET.parse(manifest)
    files=[el.get('href') for el in tree.findall('.//{*}resource/{*}file')]
    options=regular(folder) if (folder/CHECK).is_file() else office(folder)
    adapt_renderer(folder)
    options['files']=[f for f in files if f and f.endswith('.html') and (f in (
        'index.html','handlungssituation.html','informieren.html','planen.html','entscheiden.html',
        'durchfuehren.html','bewerten.html','reflektieren.html','materialien.html') or f.startswith('material/'))]
    for suffix in ('css','js'):
        update(folder/('assets/bfs-terms-position.'+suffix),(HERE/('terms_position.'+suffix)).read_text())
    update(folder/ASSETS[2], 'window.BFS_TERM_OPTIONS='+json.dumps(options,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+';\n')
    for f in files:
        if not f or not f.endswith('.html') or f=='scorm.html' or ('/' in f and not f.startswith('material/')):continue
        page=folder/f
        raw=page.read_text()
        if 'assets/bfs-terms-position.js' in raw:continue
        prefix='../'*(len(Path(f).parts)-1)
        tags=f'<link rel="stylesheet" href="{prefix}{ASSETS[0]}"><script defer src="{prefix}{ASSETS[2]}"></script><script defer src="{prefix}{ASSETS[1]}"></script>'
        # The renderer may initialize synchronously when its deferred script runs.
        if m:=re.search(r'<script\b[^>]*\bsrc="[^"]*assets/form20\.js(?:\?[^"]*)?"[^>]*>',raw):
            raw=raw[:m.start()]+tags+raw[m.start():]
        elif m:=re.search(r'</head\s*>',raw,re.I):
            raw=raw[:m.start()]+tags+raw[m.start():]
        else:
            m=re.search(r'<head\b[^>]*>',raw,re.I)
            if not m:continue
            raw=raw[:m.end()]+tags+raw[m.end():]
        update(page,raw)
    text=manifest.read_text()
    for asset in ASSETS:
        if asset not in files:text=text.replace('</resource>',f'<file href="{asset}"/>\n    </resource>',1)
    update(manifest,text)
    return list(ASSETS)
