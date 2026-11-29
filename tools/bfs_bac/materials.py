"""Place the shared material control and the term check in a BFS learner package."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import shutil

HERE = Path(__file__).resolve().parent
PHASES = ('handlungssituation', 'informieren', 'planen', 'entscheiden', 'durchfuehren', 'bewerten', 'reflektieren')
ASSETS = ('bac-materials.css', 'bac-materials.js')
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
INCLUDES = '<link rel="stylesheet" href="assets/bac-materials.css"><script defer src="assets/bac-materials.js"></script>'
ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2.5" y="6.5" width="15" height="12" rx="2"/><path d="m6 11 1.7 1.8L10.6 9M6 16h7M7 3.5h11a3 3 0 0 1 3 3v9"/></svg>'
TERM = '<div id="fachbegriffscheck" class="bfs-term-entry"><a href="begriffstraining.html" class="bfs-term-launch" aria-label="Fachbegriffscheck öffnen">'+ICON+'<span>Fachbegriffscheck</span></a></div>'


class Element:
    def __init__(self, tag, attrs, start, parent):
        self.tag, self.attrs, self.start, self.parent = tag, dict(attrs), start, parent
        self.children = []
        self.classes = set((self.attrs.get('class') or '').split())
        self.close = self.end = None


class Source(HTMLParser):
    """Index element boundaries without serializing editorial HTML, SVG or JavaScript."""
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.lines = [0, *(m.end() for m in re.finditer('\n',source))]
        self.nodes, self.stack = [], []
        self.feed(source)
        self.close()

    def pos(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1] if self.stack else None
        node = Element(tag, attrs, self.pos(), parent)
        self.nodes.append(node)
        if parent:
            parent.children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        if tag not in VOID:
            self.handle_starttag(tag, attrs)
            self.stack.pop()

    def handle_endtag(self, tag):
        for i in reversed(range(len(self.stack))):
            if self.stack[i].tag == tag:
                item = self.stack[i]
                item.close = self.pos()
                item.end = self.source.index('>', item.close) + 1
                del self.stack[i:]
                return


def replace(source, edits):
    # Separate, nonoverlapping source intervals preserve attributes/editor keys exactly.
    for start, end, new in sorted(edits, reverse=True):
        source = source[:start] + new + source[end:]
    return source


def write(path, text):
    if path.read_text() != text:
        path.write_text(text)


def include(raw):
    if 'src="assets/bac-materials.js"' not in raw:
        raw = raw.replace('</head>', INCLUDES+'</head>',1)
    return raw


def directory_only(node):
    if node.tag != 'nav' or 'gb-resources' not in node.classes:
        return False
    return bool(node.children) and all(a.tag=='a' and a.attrs.get('href')=='materialien.html' and not a.attrs.get('data-edit-link') for a in node.children)


def regular_page(path):
    original = path.read_text()
    doc = Source(original)
    edits = []
    for node in doc.nodes:
        if node.end is None:
            continue
        if directory_only(node) or 'bfs-term-entry' in node.classes:
            edits.append((node.start,node.end,''))
        elif 'data-bfs-material-menu' in node.attrs:
            # The reference opens a native disclosure on load. Let the learner collapse it.
            if 'open' not in node.attrs:
                pos=original.index('>',node.start)
                edits.append((pos,pos,' open'))
            for nav in node.children:
                if nav.tag != 'nav':
                    continue
                for a in nav.children:
                    if a.end is not None and re.search(r'Fachbegriffs[- ]?(?:check|training)',original[a.start:a.end],re.I):
                        # Historical printed activity remains available from the material catalogue.
                        edits.append((a.start,a.end,''))
    if path.stem=='handlungssituation':
        content = next((n for n in doc.nodes if 'lesson-content' in n.classes),None)
        if not content or content.close is None:
            raise ValueError(f'Handlungssituation ohne Inhaltsbereich: {path}')
        edits.append((content.close,content.close,TERM))
    new=replace(original,edits)
    if path.stem in PHASES:
        new=include(new)
    write(path,new)


def check_navigation(folder):
    path=folder/'begriffstraining.html'
    orig=path.read_text()
    # The published LS 2.1 quiz is a standalone material. The other packages
    # use the standard transitions. Do not rewrite editorial links or glossary anchors.
    swaps={
        '<a class="button" href="index.html">← Orientierung</a>':'<a class="button" href="handlungssituation.html#fachbegriffscheck">← Handlungssituation</a>',
        '<a class="button primary" href="planen.html">Zum Planen →</a>':'<a class="button primary" href="informieren.html">Zum Informieren →</a>',
        '<a href="informieren.html">Zurück zu Informieren</a>':'<a href="handlungssituation.html#fachbegriffscheck">Zurück zur Handlungssituation</a>',
        '<a href="planen.html">Weiter zu Planen</a>':'<a href="informieren.html">Weiter zu Informieren</a>',
    }
    revised=orig
    for old,new in swaps.items():
        revised=revised.replace(old,new)
    write(path,revised)


def update_phase_order(folder):
    """The LF06 Handels-SCORM derives the gate sequence from insertion order."""
    path=folder/'assets/bfs-xp-config.js'
    if not path.exists():
        return
    original=path.read_text()
    match=re.search(r'window\.BFS_LF06_PHASES\s*=\s*',original)
    if not match:
        return
    phases,length=json.JSONDecoder().raw_decode(original[match.end():])
    terms='begriffstraining.html'
    situation='handlungssituation.html'
    if list(phases)[list(phases).index(situation)+1]==terms:
        return
    ordered={}
    for name,requirements in phases.items():
        if name!=terms:
            ordered[name]=requirements
        if name==situation:
            ordered[terms]=phases[terms]
    assert phases==ordered
    write(path,original[:match.end()]+json.dumps(ordered,ensure_ascii=False)+original[match.end()+length:])


OFFICE_EXISTING = ('bueroform','einzelbuero','ergonomie','arbeitsschutz','raumakustik','nachhaltigkeit')
OFFICE_ADDITIONS = (
    ('gruppenbuero','Wie ist ein Gruppenbüro organisiert?',(
        'Ein Team nutzt gemeinsam einen Arbeitsraum.',
        'Eine Person verfügt allein über einen eigenen Arbeitsraum.',
        'Einzelne Arbeitsräume sind um eine gemeinsam genutzte Fläche angeordnet.',
    ),0,'Im Gruppenbüro können sich die Mitarbeitenden eines Teams direkt absprechen. Häufige Telefonate können andere im Raum stören.'),
    ('grossraumbuero','Was kennzeichnet ein Großraumbüro?',(
        'Je zwei Personen teilen sich einen abgeschlossenen Arbeitsraum.',
        'Alle Arbeitsplätze sind in eigenen Büros entlang eines Flurs angeordnet.',
        'Viele Arbeitsplätze befinden sich auf einer weitgehend offenen Fläche.',
    ),2,'Im Großraumbüro können Teams schnell miteinander sprechen. Für konzentrierte Arbeit sind Lärm und Ablenkung zu berücksichtigen.'),
    ('kombibuero','Woran erkennen Sie ein Kombibüro?',(
        'Alle Mitarbeitenden arbeiten ohne räumliche Trennung in einer großen Halle.',
        'Eigene Arbeitsräume sind mit gemeinsam genutzten Bereichen verbunden.',
        'Alle Mitarbeitenden eines Teams arbeiten ausschließlich im selben Arbeitsraum.',
    ),1,'Im Kombibüro kann die Rechnungsprüfung in einem ruhigen Arbeitsraum stattfinden. Für Besprechungen gibt es gemeinsame Bereiche.'),
    ('blickabstand','Welche Strecke bezeichnet der Blickabstand am Bildschirmarbeitsplatz?',(
        'Den Abstand zwischen den Augen und dem Bildschirm.',
        'Den Abstand zwischen Schreibtischkante und Tastatur.',
        'Den Abstand zwischen Bildschirm und nächster Lichtquelle.',
    ),0,'Prüfen Sie den Abstand von den Augen zum Bildschirm. Bildschirmgröße und Schriftgröße beeinflussen, welcher Abstand geeignet ist.'),
    ('fluchtweg','Was ist ein Fluchtweg?',(
        'Ein gebuchter Durchgang zwischen Lager und Wareneingang.',
        'Ein gekennzeichneter Weg, über den Beschäftigte einen gefährdeten Bereich verlassen können.',
        'Der kürzeste Weg zum Empfang während des regulären Kundenverkehrs.',
    ),1,'Die Kartons vor dem Notausgang bei Global Bike müssen weg. Der Fluchtweg muss im Notfall frei sein.'),
)


def office_cards(lesson):
    cards=lesson['quiz0']
    if len(cards)<len(OFFICE_EXISTING):
        raise ValueError('Im Büro-Check fehlen ursprüngliche Fragen.')
    for entry,term in zip(cards,OFFICE_EXISTING):
        entry.setdefault('glossary',term)
    known={entry.get('glossary') for entry in cards}
    for term,question,options,correct,feedback in OFFICE_ADDITIONS:
        if term not in known:
            cards.append({'q':question,'o':options,'k':[correct],'f':feedback,'glossary':term})


def office_quiz_renderer(folder):
    path=folder/'app.js'
    original=path.read_text()
    text=original
    if 'bac-office-term-' not in text:
        mark='form.append(f)});'
        if text.count(mark)!=1:
            raise ValueError('Kann den Anker der Büro-Begriffskarte nicht platzieren.')
        text=text.replace(mark,"""if(n===0 && q.glossary){
  f.id='bac-office-term-'+(i+1);
  f.tabIndex=-1;
  const link=document.createElement('a');
  link.className='office-term-glossar';
  link.textContent='Begriff nachschlagen';
  const from='index.html?glossarStelle='+f.id+'#handlungssituation';
  link.href='ls-glossar.html?from='+encodeURIComponent(from)+'#'+q.glossary;
  f.append(link);
}"""+mark)
    # An archived completed six-question attempt remains completed and retains its
    # score. Active attempts automatically keep their six indexed answers and can
    # continue with the five new terms. We never manufacture answers.
    old='const correct=D.quiz0.map((q,i)=>'
    new="""const completedOldCheck=state.done && D.quiz0.length>6 &&
    !Object.keys(state.q0.a || {}).some(key=>Number(key)>=6);
  const scoredCards=completedOldCheck ? D.quiz0.slice(0,6) : D.quiz0;
  const correct=scoredCards.map((q,i)=>"""
    text=text.replace(old,new)
    text=text.replace('60*qOK/Math.max(1,D.quiz0.length)','60*qOK/Math.max(1,correct.length)')
    write(path,text)


def office(folder):
    src=folder/'data.js'
    prefix='window.LESSON='
    text=src.read_text().strip()
    if not text.startswith(prefix):
        raise ValueError(f'Unbekanntes Büro-Datenformat: {src}')
    lesson=json.loads(text[len(prefix):].rstrip(';'))
    office_cards(lesson)
    office_quiz_renderer(folder)
    pages=lesson['pages']
    block=None
    for name in PHASES:
        original=pages[name]
        doc=Source(original)
        overlays=[node for node in doc.nodes if 'bfs-term-entry' in node.classes and node.end is not None]
        if overlays:
            for node in overlays:
                fragment=original[node.start:node.end]
                if 'id="quiz0"' in fragment:
                    block=fragment
            pages[name]=replace(original,[(node.start,node.end,'') for node in overlays])
    if not block:
        # Earlier office exports placed quiz0 directly inside a card.
        for name in PHASES:
            original=pages[name]
            doc=Source(original)
            mount=next((n for n in doc.nodes if n.attrs.get('id')=='quiz0'),None)
            if not mount:
                continue
            section=mount.parent
            if not section or section.tag!='section' or section.end is None:
                raise ValueError(f'Fachbegriffs-Check ohne eigene Aufgabenkarte: {src}')
            block='<details class="bfs-term-entry"><summary class="bfs-term-launch">'+ICON+'<span>Fachbegriffscheck</span></summary>'+original[section.start:section.end]+'</details>'
            pages[name]=original[:section.start]+original[section.end:]
            break
    if not block:
        raise ValueError(f'Fachbegriffs-Check fehlt: {src}')
    if 'id="fachbegriffscheck"' not in block:
        block=block.replace('<details ','<details id="fachbegriffscheck" ',1)
    pages['handlungssituation']+=block
    write(src,prefix+json.dumps(lesson,ensure_ascii=False,separators=(',',':'))+';\n')
    index=folder/'index.html'
    write(index,include(index.read_text()))
    editor=folder/'assets/editor.js'
    if editor.is_file():
        text=editor.read_text()
        text=re.sub(r"if \(route==='informieren'\)(\s*\{\s*const doc=new DOMParser\(\).parseFromString\(source,'text/html'\);\s*data\.quiz0\.forEach)",r"if (route==='handlungssituation')\1",text)
        text=text.replace("movedOfficeField ? current==='index.html#informieren'", "movedOfficeField ? current==='index.html#handlungssituation'")
        write(editor,text)
    legacy=folder/'assets/bfs-material-access.js'
    if legacy.is_file():
        text=legacy.read_text().replace('if (role==="office") { office(); return; }','if (role==="office") return; // Handled by bac-materials.js in this package.')
        write(legacy,text)


def apply(folder, reference=None):
    """Install into a BFS package. Run after initial material/editor setup, before manifest/export rebuild."""
    folder=Path(folder)
    assets=folder/'assets'
    if (folder/'handlungssituation.html').is_file() and (folder/'begriffstraining.html').is_file():
        for name in PHASES:
            regular_page(folder/(name+'.html'))
        # Orientation has no work order in the reference. Keep optional custom resources.
        for name in ('index.html','materialien.html'):
            if (folder/name).is_file():
                regular_page(folder/name)
        check_navigation(folder)
        update_phase_order(folder)
        legacy=assets/'bfs-material-access.js'
        if legacy.is_file():
            before='    if (!document.body.classList.contains("task-focus")) return "";'
            after='    const extra=document.querySelector("details.bac-task[open][data-task-id]");\n    if(extra)return validTask(extra.dataset.taskId);\n'+before
            old=legacy.read_text()
            if after not in old:
                write(legacy,old.replace(before,after))
    elif all((folder/name).is_file() for name in ('index.html','app.js','data.js')):
        office(folder)
    else:
        raise ValueError(f'Nicht unterstützte Struktur der BFS-Lernsituation: {folder}')
    for name in ASSETS:
        shutil.copyfile(HERE/name.replace('bac-materials.','materials.'),assets/name)
    return ['assets/'+name for name in ASSETS]


if __name__=='__main__':
    import sys
    for path in sys.argv[1:]:
        apply(path)
