"""Install the task view using the existing BFS learning-state engines."""
from pathlib import Path
import re
import shutil

HERE = Path(__file__).parent
FILES = ("assets/form20-task-focus.css", "assets/form20-task-focus.js")
PHASES = ("handlungssituation", "informieren", "planen", "entscheiden", "durchfuehren", "bewerten")


def _replace(source, old, new):
    if old in source:
        return source.replace(old, new, 1)
    if new not in source:
        raise ValueError(f"Unrecognized task view: {old[:75]}")
    return source


def _write(file, data):
    if file.read_text() != data:
        file.write_text(data)


def apply(folder):
    folder = Path(folder)
    assets = folder / 'assets'
    office = (folder / 'app.js').exists() and (folder / 'data.js').exists()
    for ext in ('css', 'js'):
        shutil.copyfile(HERE / f'task_focus.{ext}', assets / f'form20-task-focus.{ext}')
    pages = [folder / 'index.html'] if office else [folder / (p + '.html') for p in PHASES]
    for page in pages:
        source = page.read_text()
        if 'assets/form20-task-focus.js' not in source:
            source = source.replace('</head>', '<link rel="stylesheet" href="assets/form20-task-focus.css"></head>', 1)
            source = source.replace('</body>', '<script defer src="assets/form20-task-focus.js"></script></body>', 1)
        if page.name == 'handlungssituation.html':
            # Eight LF06 pages omitted the case-question timers that were already authored.
            md = folder / 'Lernsituation.md'
            minutes = dict(re.findall(r'data-task-id="([^"]+)"\s+data-task-minutes="([1-9]\d*)"', md.read_text())) if md.exists() else {}
            def time(match):
                tag = match.group(0)
                if 'data-task-minutes=' in tag:
                    return tag
                return tag[:-1] + f' data-task-minutes="{minutes[match[1]]}">' if match[1] in minutes else tag
            source = re.sub(r'<fieldset\b[^>]*\bdata-situation-question="([^"]+)"[^>]*>', time, source)
        _write(page, source)
    bac = assets / 'bac-focus.js'
    js = bac.read_text()
    start = js.find('      const summary = details.querySelector(')
    end = js.find("      details.addEventListener('toggle', update);", start)
    if start >= 0 and end >= 0:
        js = js[:start] + js[end:]
    js = _replace(js, 'timer?.dataset.taskMinutes);', 'timer?.dataset.taskMinutes || question.dataset.taskMinutes || 2);')
    if 'details.dataset.taskMinutes = minutes;' not in js:
        js = _replace(js, "details.dataset.taskId = id;", "details.dataset.taskId = id;\n    details.dataset.taskMinutes = minutes;")
    # Use the same green -> black -> red countdown as the phase timer.
    if 'time.style.color = remaining === 0' in js:
        js = re.sub(r"time\.style\.color = remaining === 0[^;]+;", """const fraction = 1 - remaining / total;
      const from = fraction <= .5 ? [175,202,11] : [17,17,17];
      const to = fraction <= .5 ? [17,17,17] : [180,35,24];
      const mix = fraction <= .5 ? fraction * 2 : (fraction - .5) * 2;
      time.style.color = 'rgb(' + from.map((v,i) => Math.round(v + (to[i]-v)*mix)).join(',') + ')';""", js, count=1)
    # Schedule all six oscillators against one audio timestamp even under load.
    if 'const start = audio.currentTime + delay;' in js:
        js = js.replace('      for (const delay of [0, .38, .76]) {', '      const now = audio.currentTime;\n      for (const delay of [0, .38, .76]) {', 1)
        js = js.replace('const start = audio.currentTime + delay;', 'const start = now + delay;', 1)
    _write(bac, js)
    # The reference keeps phase materials above a work assignment while focused.
    material = assets / 'bac-materials.js'
    js = material.read_text().replace("host.querySelector(officePanel) || (document.body.classList.contains('task-focus') && host.querySelector(regularPanel))", "host.querySelector(officePanel)")
    js = js.replace("const target=page.querySelector(officePanel) || page;", "const target=route()==='handlungssituation' && page.querySelector(officePanel) || page;")
    _write(material, js)
    css = assets / 'bac-focus.css'
    src = css.read_text()
    start = src.find('  body[data-phase-layout] .assignment-frame:has(')
    end = src.find('  .bac-task {', start)
    if start >= 0 and end >= 0:
        src = src[:start] + src[end:]
    _write(css, src)
    css = assets / 'fokus.css'
    src = css.read_text()
    start = src.find('body.gb-learning.task-focus .shell')
    end = src.find('body.gb-learning .task-original-preview', start)
    if start >= 0 and end >= 0:
        src = src[:start] + src[end:]
        src = re.sub(r'@media\(max-width:660px\)\{.*?\n\}', '', src, flags=re.S)
    _write(css, src)
    # Case questions with a pre-existing, independent timer use the same bell.
    extra = assets / 'zusatzzeiten.js'
    if extra.exists():
        src = extra.read_text()
        old = '          const tone = audio.createOscillator();'
        if old in src and 'for (const frequency of [880, 1320])' not in src:
            idx = src.index(old)
            end = src.index('          tone.stop(time + 0.32);', idx)+len('          tone.stop(time + 0.32);')
            src = src[:idx] + """          for (const frequency of [880, 1320]) {
            const tone = audio.createOscillator();
            const volume = audio.createGain();
            tone.frequency.value = frequency;
            volume.gain.setValueAtTime(.001, time);
            volume.gain.linearRampToValueAtTime(frequency === 880 ? .11 : .055, time + .015);
            volume.gain.exponentialRampToValueAtTime(.001, time + .32);
            tone.connect(volume);
            volume.connect(audio.destination);
            tone.start(time);
            tone.stop(time + .34);
          }""" + src[end:]
        if 'const time = audio.currentTime + delay;' in src:
            src = src.replace('        for (const delay of [0, 0.38, 0.76]) {', '        const now = audio.currentTime;\n        for (const delay of [0, 0.38, 0.76]) {', 1)
            src = src.replace('const time = audio.currentTime + delay;', 'const time = now + delay;', 1)
        _write(extra, src)
    if office:
        app = folder / 'app.js'
        src = app.read_text()
        marker = 'window.BFS_OFFICE_PATH=()=>state.v.paket;'
        if 'window.BFS_OFFICE_TASK=' not in src:
            src = _replace(src, marker, """// Task acknowledgements use the normal suspend-data transaction.
window.BFS_OFFICE_TASK={
  get: phase => Boolean(state.done || state.v['task_'+phase]),
  locked: () => readonly || state.done,
  set: (phase, checked) => {
    if (readonly || state.done || !['informieren','planen','entscheiden','durchfuehren','bewerten'].includes(phase)) return;
    if (checked) state.v['task_'+phase]=true; else delete state.v['task_'+phase];
    save();
  }
};
""" + marker)
        _write(app, src)
        resume = assets / 'bfs-resume.js'
        src = resume.read_text()
        if "'task_informieren'" not in src:
            src = _replace(src, "'case1','case2','case3','case4'", "'case1','case2','case3','case4','task_informieren','task_planen','task_entscheiden','task_durchfuehren','task_bewerten'")
            _write(resume, src)
    else:
        f = assets / 'bfs-checks-xp.js'
        src = f.read_text()
        # Only answer radios represent the learner's response. Some original
        # fieldsets also contain the chime checkbox during first render.
        src = _replace(src, "for (const input of card.querySelectorAll('input'))", "for (const input of card.querySelectorAll('input[type=radio]'))")
        old = "badge(completion,taskPoints(card.dataset.taskId,card.dataset.path || state.path || 'A'),completed(card.dataset.taskId),'XP für diesen Arbeitsauftrag');"
        if 'data-focus-points' not in src:
            src = _replace(src, old, """for (const [parent,attribute] of [[card,'data-task-points'],[card.querySelector('.task-focus-panel'),'data-focus-points']]) {
          if (!parent) continue;
          let anchor=parent.querySelector(':scope > ['+attribute+']');
          if (!anchor) {
            anchor=document.createElement('span');anchor.className='task-point-value no-print';anchor.setAttribute(attribute,'');
            const body=parent.querySelector(':scope > .assignment-body');
            parent.insertBefore(anchor,body||null);
          }
          badge(anchor,taskPoints(card.dataset.taskId,card.dataset.path || state.path || 'A'),completed(card.dataset.taskId),'XP für diesen Arbeitsauftrag');
        }""")
        _write(f, src)
    return list(FILES)
