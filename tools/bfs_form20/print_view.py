"""Align the whole-lesson print view with the order and materials of the learner view."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import shutil
from threading import Thread
from urllib.parse import quote, unquote, urlsplit

import fitz
from lxml import etree, html
from playwright.sync_api import sync_playwright

from install import ROOT, locations

TERM_HEADING = re.compile(r'^Fachbegriffs?[- ]?(?:check|training)', re.I)
STYLE = """@page{size:A4 portrait;margin:15mm 14mm 16mm}
@media print{
.pdf-document main{width:100%;max-width:none;margin:0;padding:0}
.pdf-chapter[data-bfs-print-phase]{break-before:page;margin-top:0;padding-top:4mm}
.pdf-chapter>h2{border-bottom:2px solid #afca0b;padding-bottom:2mm}
.pdf-chapter :is(h1,h2,h3,h4,legend){break-after:avoid}
.pdf-chapter :is(p,li){orphans:3;widows:3}
.pdf-chapter p:has(+ p > math[display="block"]){break-after:avoid}
.pdf-chapter p:has(> math[display="block"]){break-inside:avoid;padding-block:2mm}
.pdf-chapter .image-slot.inline-picture{display:block;max-width:42%;max-height:none;border:0;background:none;break-inside:avoid}
.pdf-chapter .image-slot.inline-picture img{width:100%;height:auto;max-height:70mm;object-fit:contain;border:0}
.pdf-chapter fieldset{min-width:0;break-inside:avoid}
.pdf-chapter .pdf-task{break-inside:auto}
.pdf-chapter :is(.pdf-notes,.pdf-squares){break-inside:avoid}
.pdf-chapter :is(.task-operator,.source-document){min-width:0;max-width:100%}
.pdf-chapter :is(.source-document,table){overflow-wrap:anywhere}
.pdf-chapter thead{display:table-header-group}
.pdf-chapter tr{break-inside:avoid}
}
.pdf-chapter .form20-inline-image-text{display:flow-root}
@media screen and (max-width:600px){.pdf-chapter .image-slot.inline-picture{max-width:100%}}"""


def heading(chapter):
    for node in chapter.xpath('./h2|./section[1]/h1|./section[1]/h2|./h1'):
        return node.text_content().strip()
    return ''


def path(href):
    return unquote(urlsplit(href).path).lower()


def remove_download_link(link):
    parent = link.getparent()
    if parent is not None and parent.tag in ('li','p') and parent.text_content().strip() == link.text_content().strip():
        parent.drop_tree()
    else:
        link.drop_tree()


def remove_print_self_review(document):
    from finish_view import classes

    for section in document.xpath(f'//section[@data-pdf-path][{classes("bac-print-review")}]'):
        section.drop_tree()
    for style in document.xpath('//head/style[@id="bac-print-review-style"]'):
        style.text=re.sub(r'\.bac-print-review li\{[^}]*\}', '', style.text or '')
        style.set('id','bac-print-organisation-style')


def add_print_peer_card(document):
    from finish_view import classes, peer_card

    for chapter in document.xpath(f'//main/section[{classes("pdf-chapter")}]'):
        if not heading(chapter).startswith('Bewerten'):
            continue
        for note in chapter.xpath(f'.//*[{classes("bfs-peer-next")} or {classes("bfs-peer-card")}]'):
            note.drop_tree()
        chapter.append(peer_card())
        head=document.find('head')
        if not head.xpath('./link[@href="assets/bfs-finish.css"]'):
            etree.SubElement(head,'link',{'rel':'stylesheet','href':'assets/bfs-finish.css'})


def arrange(folder):
    """Move intact lesson and exercise contents only. Print controls stay connected."""
    import illustrations
    import appearance
    from finish_view import PEER_TITLES, drop_links
    from material_menu import classify

    source = folder/'druckansicht.html'
    illustrations.apply_print(folder)
    appearance.update_print(folder)
    document = html.parse(source)
    chapters = document.xpath('//main/section[contains(concat(" ",@class," ")," pdf-chapter ")]')
    main = chapters[0].getparent()
    case = next(c for c in chapters if heading(c).startswith('Handlungssituation'))
    for timer in case.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," assignment-time ")]'):
        timer.drop_tree()
    for field in case.xpath('.//fieldset[@data-task-minutes]'):
        field.attrib.pop('data-task-minutes')
    inform = next(c for c in chapters if heading(c).startswith('Informieren'))
    terms = next((c for c in chapters if TERM_HEADING.match(heading(c))),None)
    if terms is None:
        block = case.xpath('.//details[contains(concat(" ",@class," ")," bfs-term-entry ")]')
        if len(block)!=1: raise ValueError(f'Kein eindeutiger Fachbegriffscheck in {source}')
        terms=etree.Element('section',{'class':'pdf-chapter'})
        etree.SubElement(terms,'h2').text='Fachbegriffscheck'
        terms.append(block[0])
    inform.addnext(terms)
    for chapter in chapters:
        if heading(chapter).startswith('Peer-Check') or chapter.xpath('./h1[starts-with(normalize-space(.),"Peer-Check")]'):
            chapter.drop_tree()
            continue
        for exercise in chapter.xpath('.//article[contains(@class,"pdf-task")]'):
            title=exercise.xpath('string(.//h3[1])').strip()
            if title in PEER_TITLES or title=='Üben und vertiefen':
                exercise.drop_tree()
        for slot in chapter.xpath('.//*[@data-edit-moodle="peer"]'):
            if heading(chapter).startswith('Bewerten'):
                for sibling in list(slot.itersiblings(preceding=True)):
                    if sibling.tag not in ('p','ul','h2'):
                        break
                    if sibling.tag=='h2' and 'Fachliche Prüfkriterien' not in sibling.text_content():
                        break
                    sibling.drop_tree()
            slot.drop_tree()
    drop_links(document.getroot())
    remove_print_self_review(document)
    add_print_peer_card(document)
    for chapter in [*chapters, terms]:
        if heading(chapter).startswith(('Handlungssituation','Informieren','Fachbegriffscheck','Planen','Entscheiden','Durchführen','Bewerten','Reflektieren')):
            chapter.set('data-bfs-print-phase','')
        if heading(chapter).startswith(('Informieren','Planen','Entscheiden','Durchführen','Bewerten','Reflektieren')):
            chapter.set('data-bfs-work-phase','')

    chapter_index = next((c for c in chapters if heading(c) in ('Materialien und Übungen','Materialien')),None)
    appendices = {chapter.get('id'):chapter for chapter in chapters if chapter.get('id') in ('pdf-uebungen','pdf-begriffe')}

    def appendix(role):
        name,title = ('pdf-begriffe','Fachbegriffe zum Nachschlagen') if role=='glossary' else ('pdf-uebungen','Übungen')
        if name not in appendices:
            section=etree.Element('section',{'class':'pdf-chapter','id':name})
            etree.SubElement(section,'h2').text=title
            main.append(section)
            appendices[name]=section
        return appendices[name]

    if chapter_index is not None:
        chapter_index[0].text='Materialien'
        for link in chapter_index.xpath('.//a[@href]'):
            role=classify(folder,link.get('href'))
            if role in ('informieren','durchfuehren','glossary'):
                group=appendix(role)
                index=group.find('ul')
                if index is None:
                    index=etree.SubElement(group,'ul')
                etree.SubElement(index,'li').append(deepcopy(link))
                remove_download_link(link)
            elif role in ('source','teacher'):
                card=next((node for node in link.iterancestors('article')),None)
                (card if card is not None else link).drop_tree()

    for section in chapters:
        name=section.get('id','')
        if not name.startswith('pdf-material-'): continue
        target='material/'+name.removeprefix('pdf-material-')+'.html'
        role=classify(folder,target)
        if role=='teacher':
            section.drop_tree()
            continue
        if role in ('glossary','informieren','durchfuehren'):
            group=appendix(role)
            end=group
            while end.getnext() is not None and end.getnext().get('data-print-appendix')==group.get('id'):
                end=end.getnext()
            if section is not end and section.get('data-print-appendix')!=group.get('id'):
                end.addnext(section)
                section.set('data-print-appendix',group.get('id'))
            continue
        for link in section.xpath('.//a[@href]'):
            if path(link.get('href')).endswith(('.md','.markdown')):
                remove_download_link(link)

    for link in main.xpath('.//a[@href]'):
        if classify(folder,link.get('href'))=='teacher':
            remove_download_link(link)
    exercises=main.xpath('./*[@id="pdf-uebungen" or @data-print-appendix="pdf-uebungen"]')
    anchor=terms
    for exercise in exercises:
        anchor.addnext(exercise)
        anchor=exercise

    head=document.find('head')
    style=head.find('./style[@id="form20-print-arrangement"]')
    if style is None:
        style=etree.SubElement(head,'style',id='form20-print-arrangement')
    style.text=STYLE
    markup=html.tostring(document.getroot(),encoding='unicode')
    source.write_text('<!doctype html>\n'+re.sub(r'(?m)^[ \t]+$','',markup)+'\n')


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass


def render_review(page, folder):
    chapters=page.locator('main > .pdf-chapter')
    review=chapters.filter(has_text=re.compile(r'^\s*Bewerten')).first
    markup=review.evaluate('e=>e.outerHTML')
    header=page.locator('.pdf-heading').first.evaluate('e=>e.outerHTML')
    for path in sorted((folder/'pdf').glob('GoodNotes-*-bewerten*.pdf')):
        code=path.stem.rsplit('-',1)[-1]
        page.evaluate('''([header, markup, code])=>{
            const main=document.querySelector('main');
            main.innerHTML=header+markup;
            const chapter=main.querySelector('.pdf-chapter');
            chapter.removeAttribute('data-bfs-print-phase');
            for(const section of chapter.querySelectorAll('[data-pdf-path]')){
                if(code && section.dataset.pdfPath!==code) section.remove();
            }
        }''',[header,markup,code if code in ('A','B','C') else ''])
        data=page.pdf(format='A4',prefer_css_page_size=True,print_background=True)
        with fitz.open(stream=data,filetype='pdf') as pdf:
            assert len(pdf)>0 and all(abs(p.rect.width-595)<3 and abs(p.rect.height-842)<3 and p.get_text().strip() for p in pdf),path
            path.write_bytes(data)


def render_printouts(folders, *, review=True):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=ROOT))
    server.request_queue_size=64
    Thread(target=server.serve_forever,daemon=True).start()

    def render(folder):
        dest=next((folder/'pdf').glob('Gesamtdokument-LS-*.pdf'))
        address=f'http://127.0.0.1:{server.server_port}/'+quote(folder.relative_to(ROOT).as_posix())+'/druckansicht.html'
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
            try:
                page=browser.new_page()
                page.route('**/*',lambda route: route.continue_() if urlsplit(route.request.url).hostname=='127.0.0.1' or urlsplit(route.request.url).scheme in ('blob','data') else route.abort())
                page.goto(address,wait_until='load')
                page.emulate_media(media='print')
                page.evaluate('Promise.all([...document.images].map(image=>image.decode().catch(()=>{})))')
                page.evaluate("document.querySelectorAll('a[href]').forEach(link=>{if(link.origin===location.origin)link.removeAttribute('href')})")
                result=page.pdf(format='A4',prefer_css_page_size=True,print_background=True)
                if review and (folder/'assets/bfs-finish.js').exists():
                    render_review(page,folder)
            finally: browser.close()
        with fitz.open(stream=result,filetype='pdf') as pdf:
            empty=[p.number for p in pdf if not p.get_text().strip() and not p.get_images() and not p.get_drawings()]
            if empty: pdf.delete_pages(empty)
            assert len(pdf)>0 and all(abs(p.rect.width-595)<3 and abs(p.rect.height-842)<3 for p in pdf),dest
            # Chromium rounds CSS millimetres to printer points. Set the exact
            # A4 media box while keeping the layout and its safety margins.
            a4=fitz.Rect(0,0,210*72/25.4,297*72/25.4)
            for sheet in pdf:
                sheet.set_mediabox(a4)
            dest.write_bytes(pdf.tobytes(garbage=3,deflate=True))
            print(folder.relative_to(ROOT),len(pdf),flush=True)

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(render,folders))
    finally:
        server.shutdown()
        server.server_close()


if __name__=='__main__':
    folders=locations()
    for folder in folders: arrange(folder)
    render_printouts(folders)
