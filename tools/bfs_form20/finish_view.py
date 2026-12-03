"""Connect the native BFS lesson state to the feedback and results screens."""
import json
from pathlib import Path
import re
import shutil

from lxml import etree, html
from paths import _review

HERE = Path(__file__).parent
PHASES = ('handlungssituation','informieren','planen','entscheiden','durchfuehren','bewerten','reflektieren')
PEER_TITLES = ('Das Produkt für den Peer-Check bereitstellen','Ein fremdes Produkt prüfen','Die empfangene Rückmeldung nutzen')
PEER_NOTE = ' den verpflichtenden Peer-Check als nächste Aktivität in deinem Moodle-Kurs.'
PEER_FALLBACK = 'Öffne in der Moodle-Kursübersicht die Aktivität „Peer-Check“ (Gegenseitige Beurteilung).'
FILES = ('assets/bfs-finish.js','assets/bfs-finish.css','assets/bfs-final-labels.js')
EXTENSION_LOGO = 'assets/global-bike-zeichen.svg'


def classes(name):
    return f'contains(concat(" ",normalize-space(@class)," "), " {name} ")'


def serialize(document,path):
    markup=html.tostring(document,encoding='unicode')
    path.write_text('<!doctype html>\n'+re.sub(r'(?m)^[ \t]+$','',markup)+'\n')


def read(path):
    return html.parse(path).getroot()


def add_extension_logo(folder):
    found = False
    keys, texts = set(), set()
    for name in ('handlungssituation.html','entscheiden.html','druckansicht.html'):
        path=folder/name
        if not path.exists():
            continue
        doc=read(path)
        changed=False
        for node in doc.xpath('//p'):
            key=node.get('data-edit-text')
            words=' '.join(node.text_content().split())
            kind=(node.get('class') or '').split()
            if 'bfs-phase-extension' not in kind and not (name=='druckansicht.html' and (key in keys or words in texts)):
                continue
            if key:
                keys.add(key)
            texts.add(words)
            found=True
            if node.xpath(f'./img[{classes("bfs-extension-logo")}]'):
                continue
            if 'bfs-phase-extension' not in kind:
                node.set('class',' '.join([*kind,'bfs-phase-extension']))
            mark=etree.Element('img',{'class':'bfs-extension-logo','src':EXTENSION_LOGO,'alt':'Global Bike','width':'56','height':'56'})
            mark.tail=node.text
            node.text=None
            node.insert(0,mark)
            changed=True
        if changed:
            if name=='druckansicht.html' and not doc.xpath('//link[@href="assets/bfs-finish.css"]'):
                etree.SubElement(doc.find('head'),'link',{'rel':'stylesheet','href':'assets/bfs-finish.css'})
            serialize(doc,path)
    if not found:
        return ()
    template=HERE.parents[1]/'Vorlagen/Lernpfaduebung/assets/global-bike.svg'
    shutil.copyfile(template,folder/EXTENSION_LOGO)
    return (EXTENSION_LOGO,)


def peer_card(slot=None):
    card=etree.Element('article',{'class':'bfs-peer-card'})
    etree.SubElement(card,'h3').text='Peer-Check in Moodle absolvieren'
    paragraph=etree.SubElement(card,'p')
    operator=etree.SubElement(paragraph,'strong',{'class':'bfs-operator'})
    operator.text='Absolviere'
    operator.tail=PEER_NOTE
    if slot is not None:
        slot.set('class','bfs-peer-link')
        slot.find('span').text=PEER_FALLBACK
        link=slot.find('a')
        link.text='Peer-Check in Moodle öffnen'
        link.set('class','button primary')
        card.append(slot)
    else:
        etree.SubElement(card,'p').text=PEER_FALLBACK
    return card


def add_peer_card(phase):
    for slot in phase.xpath(f'.//*[@data-edit-moodle="peer" and not(ancestor::*[{classes("bfs-peer-card")}])]'):
        marker=etree.Element('div')
        slot.addprevious(marker)
        marker.getparent().replace(marker,peer_card(slot))


def remove_peer(phase, folder):
    removed=[]
    for frame in phase.xpath(f'.//article[{classes("assignment-frame")}]'):
        heading=frame.xpath('string(.//h3[1])').strip()
        if heading in PEER_TITLES:
            removed.append(frame.get('data-task-id'))
            frame.drop_tree()
    slots=phase.xpath('.//*[@data-edit-moodle="peer"]')
    for slot in slots:
        if 'bfs-peer-link' in (slot.get('class') or '').split():
            continue
        for sibling in list(slot.itersiblings(preceding=True)):
            if sibling.tag not in ('p','ul','h2'):
                break
            if sibling.tag=='h2' and 'Fachliche Prüfkriterien' not in sibling.text_content():
                break
            sibling.drop_tree()
    reviews=phase.xpath('.//*[@data-bac-review]')
    if not reviews and slots:
        review=html.fragment_fromstring(_review(folder,office=(folder/'app.js').exists()))
        slots[0].addprevious(review)
        reviews=[review]
    for review in reviews:
        for paragraph in review.xpath('.//p[contains(.,"Für den Peer-Check eine Fundstelle")]'):
            paragraph.text=(paragraph.text or '').split(' Für den Peer-Check',1)[0].strip()
    add_peer_card(phase)
    return removed


def drop_links(document):
    for a in document.xpath('//a[contains(@href,"peer-check") or contains(@href,"Peer-Check")]'):
        parent=a.getparent()
        if parent.tag in ('p','li') and parent.text_content().strip()==a.text_content().strip():
            parent.drop_tree()
        else:
            a.drop_tree()


def remove_files(folder):
    manifest=folder/'imsmanifest.xml'
    raw=manifest.read_text()
    for name in re.findall(r'<file href="([^"]+)"\s*/>',raw):
        if Path(name).name.lower().startswith(('peer-check','peer_check')):
            raw=re.sub(r'\s*<file href="'+re.escape(name)+r'"\s*/>', '', raw)
            (folder/name).unlink(missing_ok=True)
    manifest.write_text(raw)


def remove_requirements(folder,ids):
    if not ids:
        return
    retired=set(ids)
    def filter_ids(value):
        if isinstance(value,list):
            return [filter_ids(item) for item in value if not isinstance(item,str) or item not in retired]
        if isinstance(value,dict):
            return {key:filter_ids(item) for key,item in value.items()}
        return value
    names=('requirements.js','bfs-xp-config.js','bfs-terms-position-data.js','form20-chrome-config.js')
    for name in names:
        path=folder/'assets'/name
        if path.exists():
            source=path.read_text()
            matches=list(re.finditer(r'window\.\w+\s*=\s*(?=[\[{])',source))
            for match in reversed(matches):
                original,end=json.JSONDecoder().raw_decode(source[match.end():])
                updated=filter_ids(original)
                if updated!=original:
                    source=source[:match.end()]+json.dumps(updated,ensure_ascii=False,separators=(',',':'))+source[match.end()+end:]
            path.write_text(source)


def practice_section(document):
    return next(iter(document.xpath('//*[@data-bfs-check-practice]')),None)


def feedback_frame(document):
    card=document.xpath('//*[@data-bac-feedback]')[0]
    if card.get('data-feedback-focus') is not None:
        for box in card.xpath('.//input[@hidden]'):
            box.attrib.pop('data-done',None)
        if not card.xpath(f'.//*[{classes("bfs-finish-hint")}]'):
            etree.SubElement(card[0],'p',{'class':'bfs-finish-hint'}).text='Schließe das Lernpaket ab, sobald du das Feedback in Moodle abgegeben hast.'
        return
    task=card.get('data-bac-retired-task')
    time=card.xpath('.//*[@data-minutes]')[0]
    prior=document.xpath('//*[@data-finish]')[0]
    number=re.search(r'-T(\d+)$',task)
    card.set('class','assignment-frame no-goodnotes')
    card.set('data-task-id',task)
    card.set('data-task-minutes',time.get('data-minutes'))
    card.set('data-task-number',number[1] if number else '1')
    card.set('data-feedback-focus','')
    card[0].set('class','assignment-body')
    slot=document.xpath('//*[@data-edit-moodle="feedback"]')[0]
    card[0].append(slot)
    etree.SubElement(card[0],'p',{'class':'bfs-finish-hint'}).text='Schließe das Lernpaket ab, sobald du das Feedback in Moodle abgegeben hast.'
    label=etree.SubElement(card,'label',{'class':'task-completion no-print','data-completion-label':'','hidden':''})
    etree.SubElement(label,'input',{'type':'checkbox','hidden':''})
    prior.set('class','button primary bfs-finish-action')
    hint=document.xpath('//*[@data-finish-hint]')[0]
    card[0].append(hint)
    prior.set('hidden','')
    for home in document.xpath('//*[contains(@class,"page-turn")]//a[@href="index.html"]'):
        home.set('href','#auswertung')
        home.text='Zur Auswertung →'


def regular(folder):
    check_path=folder/'begriffstraining.html'
    check_doc=read(check_path)
    optional=practice_section(check_doc)
    retired=[]
    for name in PHASES:
        current=folder/(name+'.html')
        doc=read(current)
        has_work=False
        if name=='reflektieren':
            feedback_frame(doc)
            has_work=True
        if name=='bewerten':
            retired.extend(remove_peer(doc,folder))
            has_work=True
        moved=doc.xpath(f'//details[{classes("form20-exercises")}]|//article[contains(@data-task-id,"-FLEX")]')
        if moved:
            if optional is None:
                optional=etree.SubElement(check_doc.find('body'),'section',{'data-bfs-check-practice':'','class':'bfs-check-practice'})
            for block in moved:
                if block.tag=='article':
                    retired.append(block.get('data-task-id'))
                    block=block.xpath(f'.//*[{classes("assignment-body")}]')[0]
                    for child in block.xpath(f'.//*[{classes("assignment-time")}]'):
                        child.drop_tree()
                    block.getparent().drop_tree()
                    block.tag='section'
                optional.append(block)
            has_work=True
        if name in ('handlungssituation','entscheiden'):
            for note in doc.xpath(f'//*[{classes("lesson-content")}]/p[not(@data-finish-hint)]'):
                if note.text_content().strip() and not note.xpath('.//a[contains(@href,"peer-check")]'):
                    note.set('class',' '.join(dict.fromkeys([*(note.get('class') or '').split(),'bfs-phase-extension'])))
                    has_work=True
        if doc.xpath('//a[contains(@href,"peer-check")]'):
            drop_links(doc)
            has_work=True
        if has_work:
            serialize(doc,current)
    if optional is not None:
        serialize(check_doc,check_path)
    remove_requirements(folder,[key for key in retired if key])
    runtime=folder/'assets/runtime.js'
    src=runtime.read_text()
    if 'setTermSkip(skipped)' not in src:
        src=src.replace('  function progress(state) {', '''  const termsCorrect = state => (window.BFS_XP?.terms || []).filter(({answer,key}, index) =>
    state.check?.[index] === Number(window.BFS_EDITOR?.current.checks?.[key]?.correct ?? answer)).length;
  function progress(state) {''',1)
        src=src.replace('checked === ids.length && !missingResponses', 'checked === ids.length && !missingResponses && !state.termSkipped && termsCorrect(state) === checkCount',1)
        src=src.replace("phase === 'begriffstraining.html' && !termCheckDone(state)","phase === 'begriffstraining.html' && !termCheckDone(state) && !state.termSkipped")
        src=src.replace('    snapshot: () => session.read(),', '''    snapshot: () => session.read(),
    setTermSkip(skipped) {
      if (Boolean(session.read().termSkipped) === skipped) return true;
      return session.change(state => { if (skipped) state.termSkipped = true; else delete state.termSkipped; });
    },
    results() {
      const state = session.read(), work = progress(state);
      const questions = requirements.responses || [];
      const firstTry = questions.filter(id => String(state.responses[id] || '').startsWith('mc:1:')).length;
      const casesCorrect = questions.filter(id => state.done.includes(id)).length;
      const terms = window.BFS_XP?.terms || [];
      const result = terms.map(({answer,key}, i) => {
        const right = Number(window.BFS_EDITOR?.current.checks?.[key]?.correct ?? answer);
        return {answer:state.check?.[i], first:state.checkFirst?.[i], right};
      });
      const caseRetries=questions.flatMap((id,index)=>state.done.includes(id) && String(state.responses[id] || '').startsWith('mc:0:')?[index]:[]);
      return {complete:state.completed, path:state.path, work, casesCorrect, firstTry, caseRetries, casesTotal:questions.length,
        terms:result, pendingTerms:Boolean(state.termSkipped), saved:session.message,
        score:window.BFS_LF06_GRADE?.(state)?.points ?? window.BFS_CURRENT_GRADE?.points ?? 0};
    },''',1)
        src=src.replace('el.disabled = state.completed || !ready || session.locked;', 'el.disabled = state.completed || session.locked;')
        src=src.replace("finishButtons.forEach(el => el.addEventListener('click', () => { if (progress(session.read()).ready) session.complete(); }));",'''finishButtons.forEach(el => el.addEventListener('click', () => {
    if (progress(session.read()).ready) session.complete(window.GB.results().score);
    window.dispatchEvent(new Event('bfs-result'));
  }));''')
        src=src.replace('    function complete() {','    function complete(score) {')
        src=src.replace("      state.completed = true;\n      dirty = true;",'''      if (api && Number.isFinite(score) && !practiceMessage) {
        try {
          set('cmi.core.score.min', '0'); set('cmi.core.score.max', '100');
          set('cmi.core.score.raw', String(score));
        } catch (cause) { error = cause.message; notify(); return false; }
      }
      state.completed = true;
      dirty = true;''',1)
        runtime.write_text(src)
    resume=folder/'assets/bfs-resume.js'
    raw=resume.read_text()
    if 'old.termSkipped' not in raw:
        resume.write_text(raw.replace('    target.completed = old.completed === true;', '    target.completed = old.completed === true;\n    if (old.termSkipped === true) target.termSkipped = true;'))


def office(folder):
    data=folder/'data.js'
    raw=data.read_text()
    pref,body=raw.split('=',1)
    lesson=json.loads(body.strip().rstrip(';'))
    pages=lesson['pages']
    review=html.fragment_fromstring(pages['bewerten'],create_parent='div')
    remove_peer(review,folder)
    for p in review.xpath(f'.//*[{classes("bac-review-intro")}]'):
        p.text=re.split(r'Für den Peer-Check',p.text or '')[0].rstrip()
    pages['bewerten']=''.join(html.tostring(n,encoding='unicode') for n in review)
    pages['reflektieren']=pages['reflektieren'].replace('Lernsituation abschließen','Lernpaket abschließen')
    if 'class="bfs-finish-hint"' not in pages['reflektieren']:
        pages['reflektieren']=pages['reflektieren'].replace('<button id="finish"',
          '<p class="bfs-finish-hint">Schließe das Lernpaket ab, sobald du das Feedback in Moodle abgegeben hast.</p><button id="finish"',1)
    data.write_text(pref+'='+json.dumps(lesson,ensure_ascii=False,separators=(',',':'))+';\n')
    app=folder/'app.js'
    text=app.read_text()
    if 'BFS_OFFICE_SET_TERM_SKIP' in text:
        app.write_text(save_office(text))
        return
    text=text.replace('function render(){', '''window.BFS_OFFICE_SET_TERM_SKIP=skipped=>{
 if (readonly || state.done) return false;
 if (skipped) state.v.termSkipped=true; else delete state.v.termSkipped;
 save(); return true;
};
window.BFS_OFFICE_RESULTS=()=>{
 const defaults=BFS_OFFICE_CHROME_STATE(), phases=['handlungssituation','informieren','planen','entscheiden','durchfuehren','bewerten'];
 const done=phases.filter(phase=>defaults[phase] || state.v['task_'+phase]).length;
 const right=[...D.pages.handlungssituation.matchAll(/data-right="(\\d+)"/g)];
 const casesCorrect=right.filter((item,i)=>state.v['case'+(i+1)]===item[1]).length;
 return {complete:state.done,path:state.v.paket,work:{checked:done,total:phases.length},casesCorrect,casesTotal:right.length,
  terms:D.quiz0.map((q,i)=>({answer:state.q0.a?.[i]?.[0],right:q.k[0]})),pendingTerms:Boolean(state.v.termSkipped),score:BFS_OFFICE_XP().points,
  saved:$('#status').textContent};
};
function render(){''',1)
    text=text.replace("if(!D.quiz0.every((q,i)=>state.q0.a?.[i]?.[0]===q.k[0]))", "if(state.v.termSkipped||!D.quiz0.every((q,i)=>state.q0.a?.[i]?.[0]===q.k[0]))")
    text=text.replace("missing.join(', ');return}state.done=true;save();render();$('#finish-msg').textContent='Lernpaket abgeschlossen.'", "missing.join(', ');window.dispatchEvent(new Event('bfs-result'));return}state.done=true;save();render();$('#finish-msg').textContent='Lernpaket abgeschlossen.';window.dispatchEvent(new Event('bfs-result'))")
    text=text.replace("if(state.done)set('cmi.core.lesson_status','completed');", "if(state.done){set('cmi.core.score.min','0');set('cmi.core.score.max','100');set('cmi.core.score.raw',BFS_OFFICE_XP().points);set('cmi.core.lesson_status','completed');}")
    app.write_text(save_office(text))
    resume=folder/'assets/bfs-resume.js'
    raw=resume.read_text()
    resume.write_text(raw.replace("'task_bewerten'", "'task_bewerten','termSkipped'",1))
    focus=folder/'assets/bac-focus.js'
    focus.write_text(focus.read_text().replace("phases.has(route) && route !== 'reflektieren'", 'phases.has(route)'))


def save_office(text):
    start=text.index('function save(){')
    end=text.index('function esc(',start)
    if 'function saveOfficeProgress' not in text:
        text=text[:start]+'''function save(){return saveOfficeProgress()}
function saveOfficeProgress(){
  window.dispatchEvent(new Event('bfs-office-progress'));
  if(readonly || practiceMessage) return false;
  try {
    const raw=JSON.stringify(state);
    if(!active){localStorage.setItem(storage,raw);return true;}
    if(raw.length>4096) throw Error('SCORM-Speichergrenze erreicht. Bitte kürzen Sie Freitextantworten.');
    const values=[['cmi.suspend_data',raw],['cmi.core.lesson_location',page]];
    if(state.done) values.push(['cmi.core.score.min','0'],['cmi.core.score.max','100'],
       ['cmi.core.score.raw',String(BFS_OFFICE_XP().points)],['cmi.core.lesson_status','completed']);
    if(!values.every(([key,value])=>set(key,value)) || api.LMSCommit('')!=='true') throw Error('Moodle hat den Speicherstand nicht bestätigt.');
    return true;
  } catch(error) {$('#status').textContent=error.message;return false;}
}
'''+text[end:]
    text=text.replace(' save(); return true;\n};\nwindow.BFS_OFFICE_RESULTS',' return save();\n};\nwindow.BFS_OFFICE_RESULTS')
    text=text.replace("state.done=true;save();render();$('#finish-msg').textContent='Lernpaket abgeschlossen.';", "state.done=true;if(!save()){state.done=false;$('#finish-msg').textContent=$('#status').textContent;window.dispatchEvent(new Event('bfs-result'));return}render();$('#finish-msg').textContent='Lernpaket abgeschlossen.';")
    return text


def connect_scorm_statistics(folder, office_package):
    script=folder/('app.js' if office_package else 'assets/runtime.js')
    source=script.read_text()
    if 'BFS_READ_SCORM_STATS' in source:
        return
    if office_package:
        marker="  saved:$('#status').textContent};"
        replacement="  scorm:active && !practiceMessage ? window.BFS_READ_SCORM_STATS?.(api) : null,\n"+marker
        assert source.count(marker)==1,script
        source=source.replace(marker,replacement,1)
    else:
        marker='      read: () => clone(state), change, flush, complete,'
        assert source.count(marker)==1,script
        source=source.replace(marker,marker+'\n      statistics: () => initialized && !finished && !practiceMessage ? window.BFS_READ_SCORM_STATS?.(api) : null,',1)
        marker='terms:result, pendingTerms:Boolean(state.termSkipped), saved:session.message,'
        assert source.count(marker)==1,script
        source=source.replace(marker,marker+' scorm:session.statistics(),',1)
    script.write_text(source)


def apply(folder, office_package):
    if office_package:
        office(folder)
    else:
        regular(folder)
    connect_scorm_statistics(folder,office_package)
    remove_files(folder)
    points=folder/'assets/points-ui.js'
    points.write_text(points.read_text().replace("document.querySelector('.main') : navigation", "document.querySelector('.main') : (navigation?.querySelector('.nav-heading') || navigation)"))
    for file in FILES[:2]:
        shutil.copyfile(HERE / Path(file).name,folder/file)
    if office_package:
        lesson=json.loads((folder/'data.js').read_text().split('=',1)[1].strip().rstrip(';'))
        term_names=[entry['q'] for entry in lesson['quiz0']]
        case=html.fragment_fromstring(lesson['pages']['handlungssituation'],create_parent='div')
    else:
        term_names=[re.sub(r'^\d+\.\s*','',name.text_content().strip()) for name in read(folder/'begriffstraining.html').xpath('//fieldset[.//input[@type="radio"]]/legend')]
        case=read(folder/'handlungssituation.html')
    case_names=[re.sub(r'^Aufgabe\s+\d+\s*·\s*','',name.text_content().strip()) for name in case.xpath('//fieldset[@data-situation-question or @data-bfs-office-case]/legend')]
    (folder/FILES[2]).write_text('window.BFS_FINAL_LABELS='+json.dumps({'termNames':term_names,'caseNames':case_names},ensure_ascii=False)+';\n')
    for f in [*folder.glob('*.html'), *folder.glob('material/*.html')]:
        if f.name in ('scorm.html','lehrkraft.html','druckansicht.html'):
            continue
        raw=f.read_text()
        if 'assets/bfs-finish.js' in raw:
            continue
        prefix='../' if f.parent.name=='material' else ''
        snippet=f'<link rel="stylesheet" href="{prefix}{FILES[1]}"><script src="{prefix}{FILES[2]}" defer></script><script src="{prefix}{FILES[0]}" defer></script>'
        f.write_text(re.sub(r'</head\s*>',snippet+'</head>',raw,count=1,flags=re.I))
    return (*FILES,*add_extension_logo(folder))
