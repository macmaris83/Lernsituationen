"""Keep source documents in material navigation and original exercises at their learning phase."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
from urllib.parse import unquote, urlsplit
import importlib.util

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bfs_bac_material_source',HERE.parent/'bfs_bac/materials.py')
source=importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)
Source=source.Source

# Verified against the contents (not just titles) of the worksheets in the 23 masters.
# The transfer instructions live under the activity; filled and blank business documents remain materials.
ROLES={
    ('LF01',f'LS0{i}'): {'informieren':['uebungen.html']} for i in (1,2,3)
}
ROLES.update({
 ('LF02','LS01'):{'informieren':[f'ue{i}.html' for i in range(1,5)]},
 ('LF02','LS02'):{'glossary':['m11.html']},
 ('LF02','LS04'):{'informieren':[f'ue{i}.html' for i in range(1,8)],'glossary':['m9.html']},
 ('LF02','LS06A'):{'informieren':['uebungen.html',*[f'ue{i}.html' for i in range(1,15)]],'glossary':['wortliste.html']},
 ('LF02','LS06B'):{'durchfuehren':['m3.html','m4.html']},
 ('LF02','LS07'):{'durchfuehren':['m4.html']},
 ('LF03','LS01'):{'informieren':['m10.html'],'durchfuehren':['m8.html','m9.html']},
 ('LF03','LS02'):{'informieren':['m6.html'],'durchfuehren':['m7.html','m8.html']},
 ('LF03','LS03'):{'informieren':['m13.html'],'durchfuehren':['m11.html','m14.html']},
 **{('LF06',f'LS0{i}'):{'glossary':['m6.html']} for i in range(1,9)}
})


def classify(folder,href):
    """Classify a package-root-relative target into material, source, glossary or its exercise phase."""
    folder=Path(folder)
    url=urlsplit(href)
    if url.scheme or url.netloc:return 'material'
    target=posixpath.normpath(unquote(url.path))
    file=PurePosixPath(target)
    if file.name in ('fachsicherung.html','orientierung.html','materialien.html'):
        return 'teacher'
    if file.suffix.lower() in {'.md','.markdown'}:return 'source'
    if file.name in ('ls-glossar.html','glossar.pdf','fachwoerter.html'):return 'glossary'
    for role,files in ROLES.get((folder.parent.name,folder.name),{}).items():
        if target in {'material/'+name for name in files}:return role
    return 'material'


def ancestor(node,predicate):
    node=node.parent
    while node:
        if predicate(node):return node
        node=node.parent
    return None


def write(path,raw):
    if path.read_text()!=raw:path.write_text(raw)


def apply_edits(raw,edits):
    return source.replace(raw,edits)


def section_contents(path, predicate, block, before=False):
    if not block:return
    raw=path.read_text()
    doc=Source(raw)
    node=next((n for n in doc.nodes if predicate(n)),None)
    if node is None or node.close is None:raise ValueError(f'Missing insertion point in {path}')
    index=node.start if before else node.close
    write(path,raw[:index]+block+raw[index:])


def sibling(node):
    if not node.parent:return None
    children=node.parent.children
    i=children.index(node)
    return children[i+1] if i+1<len(children) else None


def material_cards(folder, sources, phases):
    page=folder/'materialien.html'
    raw=page.read_text();doc=Source(raw);edits=[]
    for a in doc.nodes:
        if a.tag!='a' or not a.attrs.get('href'):continue
        card=ancestor(a,lambda n:n.tag=='article' and n.parent and 'gb-material-list' in n.parent.classes)
        if card is None:continue
        role=classify(folder,a.attrs['href'])
        if role=='material':continue
        snippet=raw[card.start:card.end]
        if role in ('informieren','durchfuehren'):phases[role].append(snippet)
        else:sources.append(('',snippet))
        edits.append((card.start,card.end,''))
    write(page,apply_edits(raw,edits).replace('Materialien und Übungen','Materialien').replace('Materialien &amp; Übungen','Materialien'))


def strip_source_downloads(folder,sources):
    # Downloads within individual material documents use their own original editor keys.
    for path in sorted((folder/'material').rglob('*.html')):
        raw=path.read_text();doc=Source(raw);edits=[]
        for a in doc.nodes:
            if a.tag!='a' or not a.attrs.get('href') or classify(folder,a.attrs['href'])!='source':continue
            if ancestor(a,lambda n:'data-bfs-material-menu' in n.attrs):continue
            href=a.attrs['href']
            target=posixpath.normpath(posixpath.join(path.parent.relative_to(folder).as_posix(),unquote(urlsplit(href).path)))
            if any(part=='..' for part in PurePosixPath(target).parts) or not (folder/target).is_file():
                raise ValueError(f'Unexpected Markdown source {path}: {href}')
            snippet=raw[a.start:a.end].replace(f'href="{escape(href,quote=True)}"',f'href="{escape(target,quote=True)}"',1)
            label=path.stem
            h1=next((n for n in doc.nodes if n.tag=='h1' and n.end),None)
            if h1:
                label=re.sub('<[^>]+>','',raw[h1.start:h1.end]).strip()
            sources.append((label,snippet))
            edits.append((a.start,a.end,''))
            # When the next original utility link shares this paragraph, move the separator as well.
            sep=sibling(a)
            if sep and sep.tag=='span' and sep.end and re.sub('<[^>]+>','',raw[sep.start:sep.end]).strip() in ('·','|','/'):
                sources[-1]=(label,raw[sep.start:sep.end]+snippet)
                edits.append((sep.start,sep.end,''))
        if edits:write(path,apply_edits(raw,edits))


def navs(folder,records,sources):
    indexes={r['href']:i for i,r in enumerate(records)}
    for path in sorted(folder.glob('*.html')):
        if path.name in ('druckansicht.html','lehrkraft.html'):continue
        raw=path.read_text()
        # Older glossary-check pages link to the same material directory with a former label.
        for old_label in ('Materialien &amp; Übungen','Materialien & Übungen','Materialien und Übungen'):
            raw=re.sub(r'(<a\b[^>]*href="(?:\.\./)*materialien\.html"[^>]*>)'+re.escape(old_label)+r'(</a>)',r'\1Materialübersicht\2',raw)
        if 'data-bfs-mref' not in raw and 'aria-label="Materialien und Übungen"' not in raw:
            write(path,raw)
            continue
        doc=Source(raw);edits=[]
        for a in doc.nodes:
            if a.tag!='a' or 'data-bfs-mref' not in a.attrs:continue
            href=posixpath.normpath(urlsplit(a.attrs['href']).path)
            if classify(folder,href)!='material':
                snippet=raw[a.start:a.end]
                if 'data-edit-' in snippet:
                    sources.append((path.stem.capitalize(),re.sub(r' data-bfs-mref="\d+"','',snippet,count=1)))
                edits.append((a.start,a.end,''));continue
            if href not in indexes:raise ValueError(f'{path}: cannot resolve retained material {href}')
            raw_link=raw[a.start:a.end]
            updated=re.sub(r'data-bfs-mref="\d+"',f'data-bfs-mref="{indexes[href]}"',raw_link,count=1)
            edits.append((a.start,a.end,updated))
        write(path,apply_edits(raw,edits).replace('aria-label="Materialien und Übungen"','aria-label="Materialien"'))


def apply(folder):
    folder=Path(folder)
    data_file=folder/'assets/bfs-materials-data.js'
    old=data_file.read_text();prefix,body=old.split('=',1)
    records=json.loads(body.rstrip('; \r\n'))
    retained=[r for r in records if classify(folder,r['href'])=='material']
    if retained!=records:
        write(data_file,prefix+'='+json.dumps(retained,ensure_ascii=False,separators=(',',':'))+';\n')
    phases=defaultdict(list);sources=[]
    navs(folder,retained,sources)
    shared=folder/'assets/bfs-material-access.js'
    write(shared,re.sub(r'    const directory=document.createElement\("a"\);\n.*?\n    nav.append\(directory\); block.append',
                        '    block.append',shared.read_text().replace('Materialien und Übungen','Materialien'),flags=re.S))
    if (folder/'materialien.html').exists():
        material_cards(folder,sources,phases)
        strip_source_downloads(folder,sources)
    # Earlier generated menus used the general material grid for the same exercise cards.
    for phase in ('informieren','durchfuehren'):
        path=folder/(phase+'.html')
        if not path.exists():continue
        txt=path.read_text()
        updated=re.sub(r'(<details class="extra-task form20-exercises"><summary>[^<]+</summary><div class=")gb-material-list',r'\1form20-exercise-list',txt)
        if updated!=txt:write(path,updated)
    for name,cards in phases.items():
        page=folder/(name+'.html')
        title='Aufgaben zum Üben und Vertiefen' if name=='informieren' or folder.parent.name=='LF03' else 'Übungsfälle bearbeiten'
        block=('<details class="extra-task form20-exercises"><summary>'+title+'</summary>'
               '<div class="form20-exercise-list">'+''.join(cards)+'</div></details>')
        # Preserve the final placement of the Fachbegriffscheck in the information phase.
        has_terms=name=='informieren' and any(n.attrs.get('id')=='fachbegriffscheck' for n in Source(page.read_text()).nodes)
        section_contents(page, lambda n:n.attrs.get('id')==('fachbegriffscheck' if has_terms else 'inhalt'),block,before=has_terms)
    if sources:
        entries=''.join((f'<li><span>{label}</span> {node}</li>' if label else f'<li>{node}</li>') for label,node in sources)
        section_contents(folder/'lehrkraft.html',lambda n:n.attrs.get('id')=='teacher-panel',
                         '<details class="teacher-card form20-sources"><summary>Bearbeitbare Quellen und ursprüngliche Begriffsblätter</summary><ul>'+entries+'</ul></details>')
    return {'material':len(retained),'exercises':sum(map(len,phases.values())),'source_links':len(sources)}
