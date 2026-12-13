"""Give every BFS-dual card six comparable alternatives and keep its answer ID."""
from collections import Counter
from copy import deepcopy
from difflib import SequenceMatcher
import json
import math
from pathlib import Path
import re

from lxml import html

HERE = Path(__file__).parent
CUSTOM = json.loads((HERE/'term_alternatives.json').read_text())
FIELD = re.compile(r'<fieldset\b[^>]*>.*?</fieldset>',re.S)
GLOSSARY_PANEL = re.compile(r'<details\b[^>]*>\s*<summary\b[^>]*>Fachbegriffe und Regeln nachschlagen</summary>.*?</details>',re.S)
STOP = set('der die das den dem des ein eine einer einen einem eines sie es ist sind und oder bei auf mit für zum zur zum an zu über von im in am aus vor nach wird werden dann noch sich ihr ihre einer nur welche welcher kann können durch wie was also'.split())


def normalized(value):
    return ' '.join(value.lower().strip(' .!?').split())


def vocabulary(value):
    return Counter(word[:6] for word in re.findall(r'[^\W\d_]+',normalized(value)) if len(word)>3 and word not in STOP)


def distractors(term, right, original, peers, custom):
    if term in custom:
        return custom[term]
    relevant = vocabulary(term + ' ' + right)
    size = len(right.split())
    pool = {normalized(value): value for value in [*peers,*original] if value.strip()}
    pool.pop(normalized(right),None)

    def priority(value):
        words = vocabulary(value)
        overlap = sum((relevant & words).values()) / math.sqrt(max(1, sum(words.values())))
        length = abs(math.log((len(value.split())+1)/(size+1)))
        original_bonus = .28 if value in original else 0
        return 2.4*overlap - 4.5*length + original_bonus

    best = []
    for candidate in sorted(pool.values(),key=priority,reverse=True):
        if any(SequenceMatcher(None,normalized(candidate),normalized(value)).ratio()>.90 for value in [right,*best]):
            continue
        best.append(candidate)
        if len(best)==5:
            return best
    raise ValueError(f'Nicht genügend unterscheidbare Antwortoptionen zu {term}')


def put_options(term, values, correct, peers, custom):
    right=values[correct]
    wrong=distractors(term,right,[v for i,v in enumerate(values) if i!=correct],peers,custom)
    assert len(set(map(normalized,[right,*wrong])))==6, term
    wrong.insert(correct,right)
    return wrong


def key(field):
    return field.get('data-edit-check') or field.get('data-card-id') or field.get('id')


def record(field):
    title=re.sub(r'^\s*\d+\.\s*','',field.find('legend').text_content()).strip()
    options=field.xpath('./label[./input[@type="radio"]]')
    choices=[label.text_content().strip() for label in options]
    right=int(field.get('data-right',field.get('data-answer','0')))
    return title, choices, right


def markup(field, choices, printed):
    labels=field.xpath('./label')
    prototype=labels[0]
    for i, value in enumerate(choices):
        label=labels[i] if i<len(labels) else deepcopy(prototype)
        if i>=len(labels):
            anchor=labels[-1] if i==len(labels) else last
            anchor.addnext(label)
            for existing in label.xpath('.//*[@data-edit-text]'):
                existing.attrib.pop('data-edit-text')
        if printed:
            label.text=None
            for element in list(label):
                label.remove(element)
            marker=html.Element('span');marker.text='○ ';marker.tail=value;label.append(marker)
        else:
            control=label.find('input')
            control.set('value',str(i))
            control.attrib.pop('checked',None)
            if len(label)>1:
                label[-1].text=value
                control.tail=None
            else:
                control.tail=' '+value
        last=label
    for link in field.xpath('.//a[contains(@href,"ls-glossar.html")]'):
        link.drop_tree()
    if not printed:
        field.set('data-bfs-six-answers','')
    return html.tostring(field,encoding='unicode',with_tail=False)


def apply(folder, pack):
    custom=CUSTOM.get(pack,{})
    if pack=='BUERO':
        source=folder/'data.js'
        prefix,raw=source.read_text().split('=',1)
        lesson=json.loads(raw.strip().rstrip(';'))
        for question in lesson['quiz0']:
            question['o']=put_options(question['q'],question['o'],question['k'][0],[],custom)
            question.pop('glossary',None)
        source.write_text(prefix+'='+json.dumps(lesson,ensure_ascii=False,separators=(',',':'))+';\n')
        return

    source=folder/'begriffstraining.html'
    text=source.read_text()
    fields=[html.fromstring(item[0]) for item in FIELD.finditer(text)]
    entries={key(field):record(field) for field in fields if field.xpath('./label/input[@type="radio"]')}
    peers=[options[right] for _,options,right in entries.values()]
    revisions={}
    for field in fields:
        if key(field) not in entries:
            continue
        term, original, right=entries[key(field)]
        revisions[key(field)]=original if field.get('data-bfs-six-answers') is not None else put_options(term,original,right,peers,custom)

    def update(match, printed=False):
        field=html.fromstring(match[0])
        choices=revisions.get(key(field))
        return markup(field,choices,printed) if choices else match[0]

    text=GLOSSARY_PANEL.sub('', text)
    text=re.sub(r'<script\b[^>]*\bsrc="assets/bac-glossary\.js"[^>]*></script>', '', text)
    source.write_text(FIELD.sub(update,text))
    print_path=folder/'druckansicht.html'
    print_path.write_text(FIELD.sub(lambda item:update(item,True),GLOSSARY_PANEL.sub('',print_path.read_text())))
    runtime=folder/'assets/runtime.js'
    runtime.write_text(runtime.read_text().replace('value.every(x => x === null || [0, 1, 2].includes(x))',
                                                   'value.every(x => x === null || (Number.isInteger(x) && x >= 0 && x < 6))'))
    resume=folder/'assets/bfs-resume.js'
    resume.write_text(resume.read_text().replace('value.every(n => n === null || [0,1,2].includes(n))',
                                                 'value.every(n => n === null || (Number.isInteger(n) && n >= 0 && n < 6))'))
    exercises=folder/'material/uebungen.js'
    if exercises.exists():
        exercises.write_text(exercises.read_text().replace('        link.hidden = value === null;',
                                                           '        if (link) link.hidden = value === null;'))
