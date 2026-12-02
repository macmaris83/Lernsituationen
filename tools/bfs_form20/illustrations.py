"""Place the lesson's own images inside the two prose cards without rewriting teacher HTML."""
from dataclasses import dataclass, field
from html import escape, unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
STYLE = 'assets/form20-illustrations.css'
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())

# Supplemental placements only use original media already shipped in the same SCORM archive.
SOURCE = {
    'LF01-LS01': ('material/Intro_Outro/LF01_LS01_1_Intro.png', 'Überblick über die Erkundung, den Vergleich und die Präsentation von Unternehmen.'),
    'LF01-LS03': ('material/Intro_Outro/LF01_LS01_3_Intro.png', 'Orientierung zur Untersuchung der Zuständigkeiten und der Zusammenarbeit bei Global Bike.'),
    'LF02-LS02': ('material/erklaerbilder/LS_2_2_Verkaufsgespraech_und_Bedarf.png', 'Bedarf im Verkaufsgespräch ermitteln, bevor ein Fahrrad empfohlen wird.'),
    'LF02-LS03': ('material/boarduebersicht.png', 'Übersicht zur Rechts- und Geschäftsfähigkeit im Kaufvertrag.'),
    'LF02-LS04': ('material/grafiken/Lernuebersicht.png', 'Lernübersicht zum Vergleich von Anfrage, Angebot und Bestellung.'),
    'LF02-LS05': ('material/boarduebersicht.png', 'Übersicht zur Prüfung von Auftragsbelegen und Zahlungen.'),
    'LF03-LS01': ('material/erklaerbilder/LS_3_1_Bestellstrategien_im_Vergleich.png', 'Bestellmenge, Bestellzeitpunkt und Bestellrhythmus bei Global Bike.'),
    'LF03-LS02': ('material/erklaerbilder/LS_3_2_ABC_Analyse_und_Lagerentscheidung.png', 'ABC-Analyse als Grundlage einer Lagerentscheidung.'),
    'LF03-LS03': ('material/erklaerbilder/LS_3_3_Lieferverzug_und_Mangel.png', 'Lieferverzug und Mangel beim Wareneingang unterscheiden.'),
    'BUERO': ('Grafiken/M02.png', 'Ergonomie am Arbeitsplatz mit Bildschirm, Beleuchtung, Sitzplatz und Bewegung.'),
}
CASE_SOURCE = {
    'LF01-LS02': ('material/Materialmedien/M2/LF01_LS01_2_M2_B01_Unterschiedliche_Interessen_Fahrradverpackung.png', 'Beispiel für unterschiedliche betriebliche Interessen bei einer Fahrradverpackung.'),
    'BUERO': ('Grafiken/Erklaerbilder/LS_6_9_M01_Bueroformen_und_Arbeitsaufgaben.png', 'Vergleich von Büroformen und den dazu passenden Arbeitsaufgaben.'),
}

@dataclass(eq=False)
class Node:
    tag: str
    attrs: dict
    start: int
    inner: int
    parent: object = None
    end: int = 0
    children: list = field(default_factory=list)

    def has(self, name):
        return name in self.attrs.get('class', '').split()

    def descendants(self):
        for child in self.children:
            yield child
            yield from child.descendants()


class SourceTree(HTMLParser):
    """Retain exact source spans, including the case-sensitive SVG and editor markup elsewhere."""
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.lines = [0] + [m.end() for m in re.finditer('\n', source)]
        self.source = source
        self.root = Node('', {}, 0, 0, end=len(source))
        self.stack = [self.root]
        self.feed(source)
        self.close()

    def source_pos(self):
        line, column = self.getpos()
        return self.lines[line-1] + column

    def append(self, tag, attrs, closed):
        start = self.source_pos(); inner = start + len(self.get_starttag_text())
        node = Node(tag, dict(attrs), start, inner, self.stack[-1], inner if closed else 0)
        self.stack[-1].children.append(node)
        if not closed: self.stack.append(node)

    def handle_starttag(self, tag, attrs):
        self.append(tag, attrs, tag in VOID)

    def handle_startendtag(self, tag, attrs):
        self.append(tag, attrs, True)

    def handle_endtag(self, tag):
        if tag in VOID: return
        for index in range(len(self.stack)-1, 0, -1):
            if self.stack[index].tag == tag:
                self.stack[index].end = self.source.index('>', self.source_pos()) + 1
                del self.stack[index:]
                return


def add_classes(tag, *names):
    match = re.search(r'\bclass\s*=\s*(["\'])(.*?)\1', tag, re.S)
    classes = match[2].split() if match else []
    classes.extend(name for name in names if name not in classes)
    value = ' '.join(classes)
    return (tag[:match.start(2)] + value + tag[match.end(2):] if match
            else tag[:-1] + ' class="' + value + '">')


def rewrite(source, edits):
    for start, end, value in sorted(edits, key=lambda e:(e[0], e[1]), reverse=True):
        source = source[:start] + value + source[end:]
    return source


def key(folder):
    ident = ElementTree.parse(folder/'imsmanifest.xml').getroot().get('identifier','').upper().replace('_','-')
    return 'BUERO' if ident == 'BFS-GLOBAL-BIKE-BUERO-SCORM12' else ident.removeprefix('BFSDUAL-')


def declared_image(folder, src):
    if not (folder/unquote(src)).is_file():
        raise FileNotFoundError(f'{folder}: missing illustration {src}')


def figure(source, node, slot, folder, fallback):
    if node:
        original = source[node.start:node.end]
        img = next(item for item in node.descendants() if item.tag == 'img')
        src, alt = img.attrs['src'], img.attrs.get('alt','')
    else:
        src, alt = fallback
        url = escape(src, quote=True)
        original = (f'<figure><a href="{url}"><img src="{url}" alt="{escape(alt,quote=True)}" '
                    'loading="lazy"></a></figure>')
    declared_image(folder, src)
    start = original.index('>') + 1
    tag = add_classes(original[:start], 'image-slot', 'inline-picture')
    tag = tag[:-1] + f' data-media-key="{slot}" data-image-slot="{slot}">'
    return tag + original[start:], src, alt


def editable_picture(markup, pack, phase, slot):
    page = 'index' if phase == 'orientation' else 'handlungssituation'
    key = ('index.html#'+page if pack=='BUERO' else page+'.html') + '::illustration-'+slot
    # Additional uses of existing assets get an editor key of their own. Leave
    # existing keys and independent image/link adjustments under teacher control.
    def add_key(match):
        tag = match[0]
        role = 'image' if match[1]=='img' else 'link'
        attribute = 'data-edit-'+role
        return tag if attribute+'=' in tag else tag[:-1]+f' {attribute}="{key}-{role}">'
    return re.sub(r'<(a|img)\b[^>]*>', add_key, markup, flags=re.I)


def read_office_page(raw, page):
    match = re.search(r'"'+page+r'"\s*:\s*', raw)
    content, end = json.JSONDecoder().raw_decode(raw, match.end())
    return content, match.end(), end


def scenario_photo(folder):
    page = folder/'handlungssituation.html'
    if not page.is_file(): return None
    tree = SourceTree(page.read_text())
    for fig in tree.root.descendants():
        if fig.tag == 'figure' and fig.has('case-figure'):
            img = next((node for node in fig.descendants() if node.tag=='img'), None)
            if img: return img.attrs['src'], img.attrs.get('alt','')
    return None


def render(folder, source, phase, pack, scope=None):
    tree = SourceTree(source)
    root = scope(tree) if scope else tree.root
    if not root: return source, 0
    pool = list(root.descendants())
    role = 'relevance' if phase == 'orientation' else 'situation-prose'
    cards = [n for n in pool if n.tag == 'section' and (n.has(role) or n.has('extra-task'))]
    if pack == 'BUERO':
        title = 'Warum lernen wir das?' if phase=='orientation' else 'Handlungssituation'
        cards = [n for n in pool if n.tag == 'section' and any(
            x.tag in ('h1','h2','h3') and title.casefold() in source[x.inner:x.end].casefold()
            for x in n.children)]
    if not cards: raise ValueError(f'{folder}: missing {phase} prose card')
    card = cards[0]
    prose_edits = []
    for para in (n for n in card.children if n.tag == 'p' and not n.has('reading-prose')):
        text = unescape(re.sub(r'<[^>]+>', '', source[para.inner:para.end])).strip()
        if len(text) >= 220:
            prose_edits.append((para.start, para.inner, add_classes(source[para.start:para.inner], 'reading-prose')))
    originals = [n for n in card.children if 'data-image-slot' in n.attrs]
    # The office page carries its h1 inside the prose card, unlike the standard
    # shell. Its first paragraph must still start at the side of the illustration.
    office_heading = next((n for n in card.children if n.tag == 'h1'), None) if pack == 'BUERO' and phase == 'situation' else None
    if originals:
        edits = prose_edits
        for fig in originals:
            raw = source[fig.start:fig.end]
            updated = editable_picture(raw, pack, phase, fig.attrs['data-image-slot'])
            if office_heading and fig.start < office_heading.end:
                edits.extend([(fig.start,fig.end,''), (office_heading.end,office_heading.end,updated)])
            elif updated != raw:
                edits.append((fig.start,fig.end,updated))
        return rewrite(source, edits), len(originals)
    figs = [n for n in pool if n.tag == 'figure' and n.has('case-figure')
            and any(c.tag=='img' for c in n.descendants())]
    if phase == 'orientation':
        # Board overviews keep the author’s disclosure, caption and full-size link.
        figs = [n for n in figs if n.parent is card or n.parent.tag == 'details']
    fallback = None
    if not figs:
        fallback = (CASE_SOURCE if phase=='situation' else SOURCE).get(pack)
        if not fallback and phase=='orientation': fallback = scenario_photo(folder)
        if not fallback: return source, 0
    edits = [*prose_edits, (card.start, card.inner, add_classes(source[card.start:card.inner], 'card', role))]
    paras = [n for n in card.children if n.tag=='p']
    for i, fig in enumerate(figs or [None]):
        slot = phase if i == 0 else f'{phase}-{i+1}'
        markup, src, alt = figure(source, fig, slot, folder, fallback)
        if i:
            position = paras[min(i,len(paras)-1)].start
        else:
            position = office_heading.end if office_heading else card.inner
        edits.append((position, position, editable_picture(markup, pack, phase, slot)))
        if not fig: continue
        replacement = ''
        if fig.parent.tag == 'details':
            caption = next((n for n in fig.children if n.tag=='figcaption'),None)
            if caption:
                text = unescape(re.sub(r'<[^>]+>', '', source[caption.inner:caption.end])).strip()
                if text: replacement = '<p>' + escape(text) + '</p>'
            replacement += f'<p><a href="{escape(src,quote=True)}">Übersicht in Originalgröße öffnen</a></p>'
        edits.append((fig.start,fig.end,replacement))
    return rewrite(source, edits), len(figs or [None])


def stylesheet(page):
    return page if STYLE in page else page.replace('</head>', f'<link rel="stylesheet" href="{STYLE}"></head>', 1)


def apply(folder):
    folder = Path(folder)
    pack = key(folder)
    counts = {}
    if pack == 'BUERO':
        data = folder/'data.js'
        raw = data.read_text()
        for phase, page in [('orientation','index'),('situation','handlungssituation')]:
            original, start, end = read_office_page(raw,page)
            new, counts[phase] = render(folder, original, phase, pack)
            if new != original:
                raw = raw[:start] + json.dumps(new, ensure_ascii=False).replace('<',r'\u003c') + raw[end:]
        if raw != data.read_text(): data.write_text(raw)
        index = folder/'index.html'
        updated = stylesheet(index.read_text())
        if updated != index.read_text(): index.write_text(updated)
    else:
        for phase, page in [('orientation','index.html'),('situation','handlungssituation.html')]:
            path = folder/page
            raw = path.read_text()
            new, counts[phase] = render(folder, raw, phase, pack)
            updated = stylesheet(new)
            if updated != raw: path.write_text(updated)
    css = (HERE/'illustrations.css').read_bytes()
    target = folder/STYLE
    if not target.is_file() or target.read_bytes() != css: target.write_bytes(css)
    manifest = folder/'imsmanifest.xml'
    raw = manifest.read_text()
    if STYLE not in raw:
        manifest.write_text(raw.replace('</resource>', f'  <file href="{STYLE}" />\n    </resource>', 1))
    return counts


def apply_print(folder):
    """Call after rebuilding druckansicht.html, before using that page to create a PDF."""
    folder = Path(folder)
    pack = key(folder)
    path = folder/'druckansicht.html'
    raw = path.read_text()
    updated = raw
    for phase, label in [('orientation','Orientierung'),('situation','Handlungssituation')]:
        def chapter(tree):
            return next((e for e in tree.root.descendants() if e.has('pdf-chapter') and any(
                n.tag=='h2' and label in tree.source[n.inner:n.end] for n in e.children)), None)
        updated, _ = render(folder, updated, phase, pack, None if pack=='BUERO' else chapter)
    updated = stylesheet(updated)
    if updated != raw: path.write_text(updated)
