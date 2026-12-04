"""Keep the original course workbooks and their phase downloads."""
from copy import deepcopy
from html import escape
import json
import re
from urllib.parse import urlsplit

import fitz
from lxml import etree, html

import paths


def office_data(folder):
    raw = (folder/'data.js').read_text().split('=', 1)[1].strip().rstrip(';')
    return json.loads(raw)


def fragment(markup):
    return html.fragment_fromstring(markup, create_parent='div')


def serialize(element):
    return html.tostring(element, encoding='unicode', with_tail=False)


def content(folder, route):
    if (folder/'data.js').exists():
        return fragment(office_data(folder)['pages'][route])
    return html.parse(folder/(route+'.html')).getroot()


def fresh_document(folder):
    page = folder/'druckansicht.html'
    tree = html.parse(page)
    chapters = tree.xpath('//section[@class="pdf-chapter"]')
    office = (folder/'app.js').exists()
    orientation, case = chapters[:2]
    feedback = next(c for c in chapters if 'Reflektieren' in c.text_content().strip()[:70])
    production = next(c for c in chapters if 'Durchführen' in c.text_content().strip()[:70])
    for old in production.xpath('.//*[@data-bac-print-evidence]'): old.drop_tree()
    for code in 'ABC':
        card=production.xpath('.//*[@data-pdf-path=$code]',code=code)[-1]
        extra=html.fromstring('<p data-bac-print-evidence=""><strong>Arbeitsnachweis · Lernpaket '+code+'</strong> '+escape(paths.evidence(folder,code))+'</p>')
        notes=card.xpath('./div[@class="pdf-notes"]')
        if notes: notes[0].addprevious(extra)
        else: card.append(extra)
    assessment = next(c for c in chapters if 'Bewerten' in c.text_content().strip()[:70])
    for old in assessment.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," bac-print-review ")]'):
        old.drop_tree()
    for old in orientation.xpath('.//*[@data-bac-organisation]'):
        old.drop_tree()
    competence = content(folder, 'index').xpath('//*[@data-bac-organisation]')[0]
    if not office:
        for previous in orientation.xpath('.//details[.//table//th[contains(.,"Fachkompetenz")]]'):
            previous.drop_tree()
    orientation.append(deepcopy(competence))
    head = tree.find('head')
    if not head.xpath('link[@href="assets/bac-organisation.css"]'):
        etree.SubElement(head,'link',rel='stylesheet',href='assets/bac-organisation.css')
    if not head.xpath('style[@id="bac-print-moodle-links"]'):
        etree.SubElement(head,'style',id='bac-print-moodle-links').text=(
            '@media print{.bfs-link-placeholder,[data-edit-moodle]:not(:has(a[href]:not([hidden]))){display:none!important}}')
    print_style=head.xpath('style[@id="bac-print-organisation-style" or @id="bac-print-review-style"]')
    style=print_style[0] if print_style else etree.SubElement(head,'style')
    style.set('id','bac-print-organisation-style')
    style.text = ('@media print{[data-bac-organisation]{break-inside:auto!important}'
                  '[data-bac-organisation] svg{max-height:88mm}}')
    if office:
        # Bring over the original case questions and glossary quiz in reading order.
        for prior in case.xpath('./section[contains(@class,"bfs-office-case-questions")]'):
            prior.drop_tree()
        question_set = deepcopy(content(folder,'handlungssituation').xpath('//*[@class and contains(@class,"bfs-office-case-questions")]')[0])
        for field in question_set.xpath('.//input'):
            field.tag='span'; field.attrib.clear(); field.text='○ '
        case.append(question_set)
        term_section = next(iter(tree.xpath('//details[contains(@class,"bfs-term-entry")]')),None)
        if term_section is not None:
            case.append(term_section)
            questions=office_data(folder)['quiz0']
            for number,q in enumerate(questions,1):
                key=f'index.html#handlungssituation::office-check-{number}'
                if term_section.xpath('.//*[@data-edit-text=$k]',k=key+'-q'):continue
                block=term_section.xpath('.//div[.//p[@data-edit-text]]')[-1]
                etree.SubElement(block,'p',{'data-edit-text':key+'-q'}).text=q['q']
                choices=etree.SubElement(block,'ul')
                for i,opt in enumerate(q['o']):
                    entry=etree.SubElement(choices,'li')
                    entry.text='○ '
                    etree.SubElement(entry,'span',{'data-edit-text':key+'-a'+str(i)}).text=opt
        for heading in orientation.xpath('.//h2[starts-with(., "Am Ende dieser Lernsituation")]'):
            following=heading.getnext()
            if following is not None and following.tag=='ul' and all(x.text_content().strip() in competence.text_content() for x in following):
                following.drop_tree()
                heading.drop_tree()
    else:
        terms = next(c for c in chapters if 'Fachbegriffscheck' in c[0].text_content())
        case.addnext(terms)
    for element in feedback.xpath('.//*[contains(concat(" ",@class," ")," pdf-notes ")]|.//label[.//input or contains(.,"Feedback abgegeben")]'):
        element.drop_tree()
    for element in feedback.xpath('.//input|.//textarea|.//button'):
        element.drop_tree()
    page.write_text('<!doctype html>\n'+serialize(tree.getroot())+'\n')
    return serialize(feedback), production, assessment


def wire_download(folder):
    if (folder/'bewerten.html').exists():
        target=folder/'bewerten.html'
        text=target.read_text()
        if 'data-bac-review-export' not in text:
            pattern=r'(<nav\b[^>]*data-phase-exports[^>]*>)(.*?)(</nav>)'
            def mark(match):
                return match[1].replace('data-phase-exports','data-bac-review-export data-phase-exports',1)+match[2]+match[3]
            text,n=re.subn(pattern,mark,text,count=1,flags=re.S)
            if n!=1: raise ValueError(f'GoodNotes-Auswahl fehlt in {folder}')
            target.write_text(text)
    javascript=folder/'assets/pdf-ui.js'
    text=javascript.read_text()
    text=text.replace("phase === 'durchfuehren' && !path()","['durchfuehren','bewerten'].includes(phase) && !path()").replace("phase === 'durchfuehren' ? '-' + path()", "['durchfuehren','bewerten'].includes(phase) ? '-' + path()")
    marker='  if (!phaseBox) return;'
    if 'phaseBox.hasAttribute(\'data-bac-review-export\')' not in text:
        if text.count(marker)!=1:raise ValueError(f'Unbekannter PDF-Export: {folder}')
        text=text.replace(marker,marker+'''
  if (phaseBox.hasAttribute('data-bac-review-export')) {
    const link = phaseBox.querySelector('a[download]');
    const original = link.getAttribute('href');
    function updateReview() {
      const selected = path();
      link.href = selected ? original.replace(/-bewerten\\.pdf$/, '-bewerten-' + selected + '.pdf') : original;
    }
    updateReview();
    window.addEventListener('bfs-progress', updateReview);
  }''')
    javascript.write_text(text)


def print_page(browser, url):
    page=browser.new_page()
    page.route('**/*', lambda route: route.continue_() if urlsplit(route.request.url).hostname == '127.0.0.1' or urlsplit(route.request.url).scheme in ('blob','data') else route.abort())
    try:
        page.goto(url,wait_until='load')
        page.emulate_media(media='print')
        page.add_style_tag(content='@media print{.bfs-link-placeholder,[data-edit-moodle]:not(:has(a[href]:not([hidden]))){display:none!important}}')
        page.evaluate('Promise.all([...document.images].map(image=>image.decode().catch(()=>{})))')
        page.evaluate("document.querySelectorAll('a[href]').forEach(link=>{if(link.origin===location.origin)link.removeAttribute('href')})")
        data=page.pdf(prefer_css_page_size=True,print_background=True)
        with fitz.open(stream=data,filetype='pdf') as pdf:
            empty=[p.number for p in pdf if not p.get_text().strip() and not p.get_images() and not p.get_drawings()]
            if empty and len(empty)<len(pdf):
                pdf.delete_pages(empty)
                return pdf.tobytes(garbage=3,deflate=True)
        return data
    finally: page.close()


def check(data):
    with fitz.open(stream=data,filetype='pdf') as pdf:
        for p in pdf:
            if not (p.get_text().strip() or p.get_images()) or abs(p.rect.width-595)>3 or abs(p.rect.height-842)>3:
                raise ValueError('Leere Seite oder falsches Papierformat')


def build(folder, browser, url, documents_only=False):
    pdf=folder/'pdf'
    base=next(pdf.glob('Gesamtdokument-LS-*.pdf'))
    number=base.stem.removeprefix('Gesamtdokument-LS-')
    office=(folder/'app.js').exists()
    name='Büro mit Zukunft' if office else html.parse(folder/'index.html').xpath('//h1')[0].text_content().strip()
    feedback,production,assessment=fresh_document(folder)
    wire_download(folder)
    data=print_page(browser,url+'/druckansicht.html')
    check(data)
    base.write_bytes(data)
    def sheet(contents,phase):
        scratch=pdf/'_bac-print.html'
        header=f'<header class="pdf-heading"><div class="pdf-brand">BBS 1 Aurich · BFS dual · LS {number}</div><h1>{escape(name)}</h1><h2>{phase}</h2></header>'
        scratch.write_text('<!doctype html><html lang="de"><meta charset="utf-8"><base href="../"><link rel="stylesheet" href="assets/pdf-document.css"><body><main>'+header+contents+'</main></body></html>')
        try:
            result=print_page(browser,url+'/pdf/'+scratch.name)
            check(result)
            return result
        finally:scratch.unlink(missing_ok=True)
    (pdf/f'GoodNotes-LS-{number}-reflektieren.pdf').write_bytes(sheet(feedback,'Moodle-Feedback'))
    assessment_sheet=deepcopy(assessment)
    for header in assessment_sheet.xpath('./h1|./h2'): header.drop_tree()
    common=sheet(serialize(assessment_sheet),'Bewerten')
    assessment_name=f'GoodNotes-LS-{number}-bewerten'
    (pdf/(assessment_name+'.pdf')).write_bytes(common)
    has_paths=bool(assessment_sheet.xpath('.//*[@data-pdf-path]'))
    for code in 'ABC':
        if has_paths:
            selected=deepcopy(assessment_sheet)
            for block in selected.xpath('.//*[@data-pdf-path and @data-pdf-path!=$code]',code=code):
                block.drop_tree()
            phase_pdf=sheet(serialize(selected),'Bewerten')
        else:
            phase_pdf=common
        (pdf/(assessment_name+'-'+code+'.pdf')).write_bytes(phase_pdf)
    if documents_only:
        return
    for code in 'ABC':
        selected=deepcopy(production)
        for field in selected.xpath('.//*[@data-pdf-path and @data-pdf-path!=$code]',code=code):
            field.drop_tree()
        for field in selected.xpath('.//h1|./h2|.//aside[@data-edit-moodle]'):field.drop_tree()
        if not selected.xpath('.//*[contains(@class,"pdf-line") or contains(@class,"pdf-squares")]'):
            selected.append(html.fromstring('<div class="pdf-notes"><p>Notizen</p>'+8*'<div class="pdf-line"></div>'+'</div>'))
        data=sheet(serialize(selected),'Durchführen · Lernweg '+code)
        (pdf/f'GoodNotes-LS-{number}-durchfuehren-{code}.pdf').write_bytes(data)
