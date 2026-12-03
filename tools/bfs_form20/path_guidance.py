"""Show the existing product expectations before and after the BFS learning-path choice."""
import json
import re

from lxml import etree, html

from finish_view import classes, read, serialize
from paths import evidence, review_steps


def note(folder, code, name='aside', *, checks=True):
    guide=etree.Element(name,{'class':'bfs-path-guide'})
    heading=etree.SubElement(guide,'strong',{'class':'bfs-path-guide-label'})
    heading.text='Schwerpunkt beim Ausarbeiten'
    detail=etree.SubElement(guide,'span',{'class':'bfs-path-guide-text'})
    detail.text=evidence(folder,code)
    if checks:
        check=etree.SubElement(guide,'span',{'class':'bfs-path-guide-check'})
        latest=review_steps(folder,code)[-1]
        etree.SubElement(check,'strong',{'class':'bfs-path-guide-label'}).text='Woran du dein Ergebnis prüfst'
        etree.SubElement(check,'span').text=latest[1]
    return guide


def update_choice(article, folder, *, printed=False):
    fields=article.xpath(f'.//fieldset[{classes("gb-choice")}]')
    if not fields:
        return
    field=fields[0]
    body=field.getparent()
    status=next((element for element in body if 'bfs-choice-status' in (element.get('class') or '').split()),None)
    timings=[child for child in body if 'assignment-time' in (child.get('class') or '').split()]
    if printed:
        timings=body.xpath(f'./*[{classes("pdf-notes")}]')
    if timings:
        timings[0].addprevious(field)
    else:
        body.append(field)
    if status is not None:
        field.addnext(status)
    for text in body.xpath('.//p//text()'):
        if 'oben auf der Seite' not in text:
            continue
        parent=text.getparent()
        if text.is_tail:
            parent.tail=parent.tail.replace('oben auf der Seite','aus den Wahlkarten')
        else:
            parent.text=parent.text.replace('oben auf der Seite','aus den Wahlkarten')
    for label in field.xpath('.//label'):
        control=label.find('input')
        match=re.match(r'^\s*([ABC])\b',label.xpath('string(.//strong[1])'))
        code=control.get('value') if control is not None else match[1] if match else ''
        if code in ('A','B','C') and not label.xpath(f'./*[{classes("bfs-path-guide")}]'):
            label.append(note(folder,code,'span',checks=False))


def update_execution(doc, folder, *, printed=False):
    panes=doc.xpath(f'//article[{classes("pdf-task")}][@data-pdf-path]' if printed
                    else f'//article[{classes("assignment-frame")}][@data-path]')
    for card in panes:
        code=card.get('data-pdf-path' if printed else 'data-path')
        body=card if printed else card.xpath(f'.//*[{classes("assignment-body")}]')[0]
        if body.xpath(f'./*[{classes("bfs-path-guide")}]'):
            continue
        generated=body.xpath('./*[@data-bac-print-evidence or @data-bac-evidence]')
        guide=note(folder,code)
        if generated:
            field=generated[0]
            existing=field.xpath('./span[@data-edit-text]')
            if existing:
                guide[1].set('data-edit-text',existing[0].get('data-edit-text'))
            field.addprevious(guide)
            field.drop_tree()
        else:
            timings=body.xpath(f'./*[{classes("pdf-notes")} or {classes("assignment-time")}]')
            if timings:timings[0].addprevious(guide)
            else:body.append(guide)


def update_review(doc, folder, *, printed=False):
    groups=doc.xpath(f'//section[{classes("bac-print-review")}][@data-pdf-path]' if printed else '//section[@data-bac-review-path]')
    for group in groups:
        code=group.get('data-pdf-path' if printed else 'data-bac-review-path')
        if not group.xpath(f'./*[{classes("bfs-path-guide")}]'):
            group.insert(1,note(folder,code,checks=False))


def office(folder):
    data=folder/'data.js'
    prefix,raw=data.read_text().split('=',1)
    lesson=json.loads(raw.strip().rstrip(';'))
    choice=html.fragment_fromstring(lesson['pages']['entscheiden'],create_parent='div')
    delivery=html.fragment_fromstring(lesson['pages']['bewerten'],create_parent='div')
    for code,card in zip('ABC',choice.xpath(f'.//article[{classes("package-task")}]'),strict=True):
        if not card.xpath(f'./*[{classes("bfs-path-guide")}]'):
            card.append(note(folder,code,checks=False))
        output=html.fragment_fromstring(lesson['materials'][code],create_parent='div')
        if not output.xpath(f'.//*[{classes("bfs-path-guide")}]'):
            output.append(note(folder,code))
        lesson['materials'][code]=inner(output)
    update_review(delivery,folder)
    lesson['pages']['entscheiden']=inner(choice)
    lesson['pages']['bewerten']=inner(delivery)
    data.write_text(prefix+'='+json.dumps(lesson,ensure_ascii=False,separators=(',',':'))+';\n')


def inner(element):
    return (element.text or '')+''.join(html.tostring(child,encoding='unicode') for child in element)


def apply(folder, *, office_package):
    if office_package:
        office(folder)
    else:
        path=folder/'entscheiden.html'
        doc=read(path)
        for card in doc.xpath('//*[@data-bfs-choice]'):
            update_choice(card,folder)
        serialize(doc,path)
        for phase,update in (('durchfuehren',update_execution),('bewerten',update_review)):
            path=folder/(phase+'.html')
            doc=read(path)
            update(doc,folder)
            serialize(doc,path)
    print_path=folder/'druckansicht.html'
    doc=read(print_path)
    for region in doc.xpath(f'//article[{classes("pdf-task")}][.//fieldset[{classes("gb-choice")}]]'):
        update_choice(region,folder,printed=True)
    update_execution(doc,folder,printed=True)
    update_review(doc,folder,printed=True)
    serialize(doc,print_path)
