/* Nachschlagen ohne Wechsel der Aufgabe oder Änderung des Lernstands. */
(() => {
  'use strict';
  const entries = window.LS_GLOSSARY;
  if (!Array.isArray(entries) || !entries.length || document.body.dataset.teacher) return;
  const make = (tag, value, cls) => {
    const el = document.createElement(tag);
    if (value) el.textContent = value;
    if (cls) el.className = cls;
    return el;
  };
  function button(label, cls) {
    const b = make('button', '', cls); b.type = 'button'; b.setAttribute('aria-label', label); return b;
  }
  const root = document.querySelector('.lesson-content');
  if (!root) return;
  const spellings = entry => [entry.term, ...(entry.aliases || [])];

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
  const caseLabel = 'Beispiel';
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
  // Ausgeschriebene Namen und redaktionelle Aliasse haben immer Vorrang vor
  // gebeugten Formen. Sonderformen bleiben im Glossar der jeweiligen LS.
  const key = value => value.toLocaleLowerCase('de').replace(/\s+/g, ' ').replace(/[‑‐]/g, '-');
  const known = new Map(entries.flatMap(entry => spellings(entry).map(name => [key(name), entry.term])));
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
        const lookup = button(word + ' erklären', 'ls-glossary-inline');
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
  const byTerm = new Map(entries.map(entry => [entry.term, entry]));
  let current, inputMode, suppressedHover, suppressFocus;
  fly.tabIndex = -1;
  function dismiss() {
    current?.removeAttribute('aria-describedby');
    current = inputMode = null;
    fly.hidden = true;
    fly.replaceChildren();
  }
  function place() {
    if (!current) return;
    if (!current.isConnected) return dismiss();
    const viewport = window.visualViewport;
    const left = viewport?.offsetLeft ?? 0, top = viewport?.offsetTop ?? 0;
    const width = viewport?.width ?? innerWidth, height = viewport?.height ?? innerHeight;
    const right = left + width, bottom = top + height;
    const margin = 8, gap = 14;
    const box = current.getBoundingClientRect();
    fly.style.maxWidth = Math.max(1, width - 2 * margin) + 'px';
    fly.style.maxHeight = Math.max(1, height - 2 * margin) + 'px';
    const above = Math.max(0, Math.min(height - 2 * margin, box.top - top - margin - gap));
    const below = Math.max(0, Math.min(height - 2 * margin, bottom - margin - box.bottom - gap));
    const useAbove = above >= fly.offsetHeight || (below < fly.offsetHeight && above >= below);
    fly.style.maxHeight = Math.max(1, useAbove ? above : below) + 'px';
    const x = box.left + (box.width - fly.offsetWidth) / 2;
    const y = useAbove ? box.top - fly.offsetHeight - gap : box.bottom + gap;
    fly.style.left = Math.max(left + margin, Math.min(right - fly.offsetWidth - margin, x)) + 'px';
    fly.style.top = Math.max(top + margin, Math.min(bottom - fly.offsetHeight - margin, y)) + 'px';
  }
  function preview(node, mode) {
    if (!node) return dismiss();
    if (node === current) {
      inputMode = mode;
      return;
    }
    dismiss();
    current = node;
    inputMode = mode;
    const entry = byTerm.get(node.dataset.term);
    const [meaning, example] = explanation(entry);
    const exampleBox = make('div', '', 'ls-glossary-example');
    exampleBox.append(exampleHeading(), make('p', example));
    fly.replaceChildren(make('strong', entry.term), make('p', meaning), exampleBox);
    fly.hidden = false;
    fly.scrollTop = 0;
    node.setAttribute('aria-describedby', fly.id);
    place();
  }
  const inline = element => element?.closest?.('.ls-glossary-inline');
  // Der Abstand zwischen Wort und Vorschau bleibt beim Lesen überquerbar.
  // Tastaturfokus hat Vorrang vor nebensächlichen Mausbewegungen.
  function crossingGap(x, y) {
    const word = current.getBoundingClientRect(), card = fly.getBoundingClientRect();
    const between = card.bottom <= word.top
      ? y >= card.bottom - 1 && y <= word.top + 1
      : card.top >= word.bottom && y >= word.bottom - 1 && y <= card.top + 1;
    return between && x >= Math.min(word.left, card.left) && x <= Math.max(word.right, card.right);
  }
  function mouse(e) {
    if (e.pointerType !== 'mouse') return;
    const node = inline(e.target);
    if (suppressedHover && node !== suppressedHover) suppressedHover = null;
    if (inputMode === 'focus') return;
    if (current && (node === current || fly.contains(e.target) || crossingGap(e.clientX, e.clientY))) return;
    if (node && node !== suppressedHover && root.contains(node)) preview(node, 'hover');
    else if (current && inputMode === 'hover') dismiss();
  }
  document.addEventListener('pointerover', mouse);
  document.addEventListener('pointermove', mouse);
  document.addEventListener('pointerout', e => {
    if (e.pointerType === 'mouse' && !e.relatedTarget) {
      suppressedHover = null;
      if (inputMode === 'hover') dismiss();
    }
  });
  function follow(e) {
    if (fly.contains(e.target)) return;
    const point = e.touches[0];
    const target = point && document.elementFromPoint(point.clientX, point.clientY);
    if (fly.contains(target)) return;
    const node = e.touches.length === 1 && inline(target);
    if (node && root.contains(node)) preview(node, 'touch');
    else if (inputMode === 'touch') dismiss();
  }
  for (const type of ['touchstart','touchmove']) document.addEventListener(type, follow, {passive:true});
  document.addEventListener('touchcancel', () => {if (inputMode === 'touch') dismiss();});
  document.addEventListener('pointerdown', e => {
    if (fly.contains(e.target)) return;
    const node = inline(e.target);
    if (!node || !root.contains(node)) dismiss();
    else if (e.pointerType !== 'mouse') preview(node, 'touch');
  }, true);
  root.addEventListener('focusin', e => {
    const node = inline(e.target);
    if (node && node !== suppressFocus && node.matches(':focus-visible')) preview(node, 'focus');
  });
  root.addEventListener('focusout', e => {
    if (current === inline(e.target) && !fly.contains(e.relatedTarget)) dismiss();
  });
  fly.addEventListener('focusout', e => {
    if (e.relatedTarget !== current) dismiss();
  });
  document.addEventListener('keydown', e => {
    if (!current) return;
    if (e.key === 'Escape') {
      e.stopPropagation();
      const node = current;
      const returnFocus = fly.contains(document.activeElement);
      suppressedHover = node;
      dismiss();
      if (returnFocus) {
        suppressFocus = node;
        node.focus({preventScroll:true});
        suppressFocus = null;
      }
      return;
    }
    // Lange Erläuterungen lassen sich auch ohne Maus lesen; Tab bleibt frei.
    if (inputMode !== 'focus' || e.target !== current || fly.scrollHeight <= fly.clientHeight) return;
    const step = {ArrowDown:40, ArrowUp:-40, PageDown:fly.clientHeight, PageUp:-fly.clientHeight}[e.key];
    if (step !== undefined) {
      e.preventDefault();
      e.stopPropagation();
      fly.scrollTop += step;
    }
  }, true);
  window.addEventListener('scroll', e => {
    if (!(e.target instanceof Node) || !fly.contains(e.target)) place();
  }, true);
  window.addEventListener('resize', place);
  window.visualViewport?.addEventListener('resize', place);
  window.visualViewport?.addEventListener('scroll', place);
  root.addEventListener('click', event => {
    const lookup = event.target.closest('.ls-glossary-inline');
    if (!lookup) return;
    event.stopPropagation();
    suppressedHover = null;
    preview(lookup, event.detail === 0 || lookup.matches(':focus-visible') ? 'focus' :
      event.pointerType === 'touch' || (current === lookup && inputMode === 'touch') ? 'touch' : 'hover');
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
