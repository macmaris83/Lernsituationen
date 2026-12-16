/* Nachschlagen ohne Wechsel der Aufgabe oder Änderung des Lernstands. */
(() => {
  'use strict';
  const entries = window.LS_GLOSSARY;
  if (!Array.isArray(entries) || !entries.length || !window.HTMLDialogElement?.prototype.showModal || document.body.dataset.teacher) return;
  const make = (tag, value, cls) => {
    const el = document.createElement(tag);
    if (value) el.textContent = value;
    if (cls) el.className = cls;
    return el;
  };
  function button(label, cls) {
    const b = make('button', '', cls); b.type = 'button'; b.setAttribute('aria-label', label); b.setAttribute('aria-haspopup', 'dialog'); return b;
  }
  const modal = make('dialog', '', 'ls-glossary-modal');
  const title = make('h2', 'Glossar'); title.id = 'ls-glossary-title'; modal.setAttribute('aria-labelledby', title.id);
  const search = make('input'); search.type = 'search'; search.id = 'ls-glossary-search';
  const label = make('label', 'Fachbegriff suchen'); label.htmlFor = search.id;
  const close = make('button', 'Schließen'); close.type = 'button';
  const list = make('dl');
  const empty = make('p', 'Keine passenden Fachbegriffe gefunden.'); empty.setAttribute('role', 'status'); empty.hidden = true;
  const heading = make('div', '', 'ls-glossary-heading');
  const all = make('button', 'Alle Begriffe'); all.type = 'button';
  heading.append(title, all, close);
  modal.append(heading, label, search, list, empty);
  const launch = button('Glossar öffnen', 'ls-glossary-launch'); launch.append(document.createTextNode('Glossar'));
  const root = document.querySelector('.lesson-content');
  if (!root) return;
  // Außerhalb des bearbeitbaren Inhalts. Der feste obere Rand bleibt für
  // Materialzugriff, Punkteanzeige und den Hinweis zum Fachbegriffscheck frei.
  const materialBar = document.querySelector('.material-topbar');
  if (materialBar) materialBar.append(launch);
  else root.before(launch);
  document.body.append(modal);
  const ordered = [...entries].sort((a, b) => a.term.localeCompare(b.term, 'de'));
  const normalize = s => s.toLocaleLowerCase('de').normalize('NFD').replace(/\p{M}/gu, '').replace(/ß/g, 'ss').replace(/\s+/g, ' ');
  const spellings = entry => [entry.term, ...(entry.aliases || [])];
  const searchText = ordered.map(entry => normalize([...spellings(entry), entry.definition, entry.context].join(' ')));
  let trigger;

  // Ältere BRC-Einträge schließen mit einem Anwendungssatz statt eines eigenen
  // Kontextfelds. Keine Trennung nach einer Tageszahl wie „11. November“.
  function explanation(entry) {
    if (entry.context) return [entry.definition, entry.context];
    const parts = entry.definition.match(/^(.+(?:\p{L}|M\d)[.!?])\s+([\p{Lu}\d].*)$/u);
    return parts ? [parts[1], parts[2]] : [entry.definition, ''];
  }
  const cases = {
    'LG01-LS01':'Geschäftsidee', 'LG01-LS02':'Gründungsberatung', 'LG01-LS03':'Businessplan',
    'LG01-LS04':'Pitch', 'LG01-LS05':'Rechtsformwahl', 'LG01-LS06':'Auftrag von Küstengrün',
    'LG05-LS04':'Lieferkette für NoordVers', 'LG05-LS05':'Personalplanung',
    'LG05-LS06':'Schichtmodelle', 'LG05-LS07':'Teamführung', 'LG05-LS08':'Reorganisation',
    'LG05-LS09':'Betriebsrat', 'LG05-LS10':'Pilotprojekt'
  };
  const topic = cases[window.SOZPAED?.id?.replace(/^BRC-/, '')];
  const caseLabel = topic ? 'BioCasa · ' + topic : 'Fallbeispiel';
  function exampleHeading() {
    const heading = make('strong', caseLabel);
    if (topic) {
      const logo = make('img');
      logo.src = 'assets/biocasa-logo.svg';
      logo.alt = '';
      logo.width = logo.height = 56;
      logo.style.cssText = 'flex:none;object-fit:contain;margin:0;width:56px;height:56px';
      heading.style.cssText = 'display:flex;align-items:center;gap:6px;line-height:1.25';
      heading.prepend(logo);
    }
    return heading;
  }
  function draw(exact) {
    const query = normalize(search.value.trim());
    const found = ordered.filter((entry, index) => exact ? entry.term === exact : searchText[index].includes(query));
    all.hidden = !(exact || query);
    list.replaceChildren();
    for (const item of found) {
      const [definition, example] = explanation(item);
      const dt = make('dt', item.term), dd = make('dd', definition);
      if (item.aliases?.length) dd.append(make('div', item.aliases.join(' · '), 'ls-glossary-aliases'));
      if (example) {
        const box = make('div', '', 'ls-glossary-example');
        box.append(exampleHeading(), make('p', example));
        dd.append(box);
      }
      list.append(dt, dd);
    }
    empty.hidden = Boolean(found.length);
    modal.scrollTop = 0;
  }
  function open(term, source) {
    trigger = source;
    search.value = term;
    draw(term);
    if (!modal.open) modal.showModal();
    search.focus({preventScroll: true});
    search.select();
  }
  search.addEventListener('input', () => draw());
  all.addEventListener('click', () => open('', trigger));
  launch.addEventListener('click', () => open('', launch));
  close.addEventListener('click', () => modal.close());
  modal.addEventListener('close', () => {
    if (trigger?.isConnected) trigger.focus({preventScroll: true});
  });
  modal.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || event.isComposing) return;
    event.preventDefault();
    event.stopPropagation();
    modal.close();
  });

  // Ausgeschriebene Namen und redaktionelle Aliasse haben immer Vorrang vor
  // gebeugten Formen. Sonderformen bleiben im Glossar der jeweiligen LS.
  const key = value => value.toLocaleLowerCase('de').replace(/\s+/g, ' ').replace(/[‑‐]/g, '-');
  const known = new Map(ordered.flatMap(entry => spellings(entry).map(name => [key(name), entry.term])));
  const escape = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/ /g, '\\s+').replace(/-/g, '[-‑‐]');
  const adjective = /^([a-zäöüß]{4,})e[snrm]? (.+)$/;
  for (const name of [...known.keys()]) {
    const parts = adjective.exec(name);
    if (!parts) continue;
    for (const end of ['e', 'en', 'em', 'er', 'es']) {
      const variant = parts[1] + end + ' ' + parts[2];
      if (!known.has(variant)) known.set(variant, known.get(name));
    }
  }
  const pattern = [...known.keys()].sort((a,b) => b.length - a.length).map(escape).join('|');
  const matches = new RegExp('(^|[^\\p{L}\\p{N}])(' + pattern + ')(?:ern|en|er|es|e|n|s)?(?![\\p{L}\\p{N}])', 'giu');
  const regions = '.assignment-body,[data-case-prose],.situation-prose,.situation-text,.source-document,.relevance,.material-content,.priority-section';
  const skip = 'a,button,input,textarea,select,summary,label,nav,header,footer,dialog,script,style,svg,.operator,.task-original-preview,.quiz-check,.microchecks,.book-reference,.assignment-time,[contenteditable],[data-assessment-widget],[aria-hidden="true"]';

  function decorate(region) {
    if (region.closest(skip)) return;
    const used = new Set([...region.querySelectorAll('.ls-glossary-inline')].map(b => b.dataset.term));
    const walker = document.createTreeWalker(region, NodeFilter.SHOW_TEXT, {
      acceptNode: node => node.parentElement.closest(skip) || node.parentElement.closest(regions) !== region
        ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const fragment = document.createDocumentFragment();
      let end = 0;
      for (const match of node.data.matchAll(matches)) {
        const term = known.get(key(match[2]));
        const start = match.index + match[1].length;
        const word = match[0].slice(match[1].length);
        // Gewichtsangaben und kurze Abkürzungen nicht als flektierte Nomen lesen.
        if (!term || used.has(term) || (match[2].length <= 3 && word !== match[2]) ||
            (term === 'KG' && word === 'kg')) continue;
        const lookup = button(word + ' im Glossar nachschlagen', 'ls-glossary-inline');
        lookup.prepend(document.createTextNode(word));
        lookup.dataset.term = term;
        fragment.append(node.data.slice(end, start), lookup);
        used.add(term);
        end = start + word.length;
      }
      if (end) {
        fragment.append(node.data.slice(end));
        node.replaceWith(fragment);
      }
    }
  }
  // Touch coordinates follow the finger even with implicit pointer capture.
  const fly = make('aside', '', 'ls-term-preview');
  fly.hidden = true;
  fly.id = 'ls-term-preview';
  fly.setAttribute('role', 'tooltip');
  document.body.append(fly);
  const byTerm = new Map(ordered.map(entry => [entry.term, entry]));
  let current, lastTouch = -Infinity;
  function dismiss() {
    current?.removeAttribute('aria-describedby');
    current = null;
    fly.hidden = true;
  }
  function preview(node) {
    if (!node || modal.open) return dismiss();
    if (node === current) return;
    dismiss();
    current = node;
    const entry = byTerm.get(node.dataset.term);
    const [meaning, example] = explanation(entry);
    fly.replaceChildren(make('strong', entry.term), make('p', meaning),
      exampleHeading(), make('p', example));
    fly.hidden = false;
    node.setAttribute('aria-describedby', fly.id);
    const box = node.getBoundingClientRect();
    const x = box.left + (box.width - fly.offsetWidth) / 2;
    const above = box.top - fly.offsetHeight - 14;
    const y = above >= 8 ? above : box.bottom + 14;
    fly.style.left = Math.max(8, Math.min(innerWidth - fly.offsetWidth - 8, x)) + 'px';
    fly.style.top = Math.max(8, Math.min(innerHeight - fly.offsetHeight - 8, y)) + 'px';
  }
  const inline = element => element?.closest?.('.ls-glossary-inline');
  root.addEventListener('pointerover', e => {
    if (e.pointerType === 'mouse') preview(inline(e.target));
  });
  root.addEventListener('pointerout', e => {
    if (e.pointerType === 'mouse' && inline(e.target) !== inline(e.relatedTarget)) dismiss();
  });
  function follow(e) {
    lastTouch = performance.now();
    const point = e.touches[0];
    preview(e.touches.length === 1 && inline(document.elementFromPoint(point.clientX, point.clientY)));
  }
  for (const type of ['touchstart','touchmove']) document.addEventListener(type, follow, {passive:true});
  document.addEventListener('touchcancel', dismiss);
  document.addEventListener('pointerdown', e => {
    if (!inline(e.target)) dismiss();
    else if (e.pointerType !== 'mouse') {
      lastTouch = performance.now();
      preview(inline(e.target));
    }
  }, true);
  root.addEventListener('focusin', e => {
    if (inline(e.target)?.matches(':focus-visible')) preview(inline(e.target));
  });
  root.addEventListener('focusout', dismiss);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && current) {e.stopPropagation(); dismiss();}
  }, true);
  window.addEventListener('scroll', dismiss, true);
  window.addEventListener('resize', dismiss);
  root.addEventListener('click', event => {
    const lookup = event.target.closest('.ls-glossary-inline');
    if (!lookup) return;
    event.stopPropagation();
    if (event.detail && (event.pointerType === 'touch' || performance.now() - lastTouch < 800)) {
      preview(lookup);
      return;
    }
    dismiss();
    open(lookup.dataset.term, lookup);
  }, true);
  // Der Aufgabenfokus kann die Vorschau aus dem aktuellen DOM klonen.
  // Im geschlossenen Akkordeon bleibt der Wortlaut ohne zweite Schaltfläche.
  function refresh() {
    observer.disconnect();
    root.querySelectorAll('.task-original-preview .ls-glossary-inline').forEach(b => b.replaceWith(b.textContent));
    root.querySelectorAll(regions).forEach(decorate);
    observer.observe(root, {childList: true, subtree: true});
  }
  const observer = new MutationObserver(records => {
    if (records.some(r => r.target.closest(regions) ||
      [...r.addedNodes].some(n => n.nodeType === 1 && (n.matches(regions) || n.querySelector(regions))))) refresh();
  });
  refresh();
})();
