/* Nachschlagen ohne Wechsel der Aufgabe oder Änderung des Lernstands. */
(() => {
  'use strict';
  const entries = window.LS_GLOSSARY;
  if (!Array.isArray(entries) || !entries.length || typeof HTMLDialogElement === 'undefined') return;
  const make = (tag, value, cls) => {
    const el = document.createElement(tag);
    if (value) el.textContent = value;
    if (cls) el.className = cls;
    return el;
  };
  const icon = () => {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('fill', 'none');
    svg.setAttribute('stroke', 'currentColor');
    svg.setAttribute('stroke-width', '2');
    const lens = document.createElementNS(ns, 'circle');
    lens.setAttribute('cx', '10.5'); lens.setAttribute('cy', '10.5'); lens.setAttribute('r', '6');
    const handle = document.createElementNS(ns, 'path');
    handle.setAttribute('d', 'm15 15 5 5');
    svg.append(lens, handle);
    return svg;
  };
  function button(label, cls) {
    const b = make('button', '', cls); b.type = 'button'; b.setAttribute('aria-label', label); b.title = label; b.append(icon()); return b;
  }
  const modal = make('dialog', '', 'ls-glossary-modal');
  const title = make('h2', 'Glossar'); title.id = 'ls-glossary-title'; modal.setAttribute('aria-labelledby', title.id);
  const search = make('input'); search.type = 'search'; search.id = 'ls-glossary-search';
  const label = make('label', 'Fachbegriff suchen'); label.htmlFor = search.id;
  const close = make('button', 'Schließen'); close.type = 'button';
  const list = make('dl');
  const empty = make('p', 'Keine passenden Fachbegriffe gefunden.'); empty.setAttribute('role', 'status'); empty.hidden = true;
  const heading = make('div', '', 'ls-glossary-heading');
  heading.append(title, close);
  modal.append(heading, label, search, list, empty);
  const launch = button('Glossar öffnen', 'ls-glossary-launch'); launch.append(document.createTextNode('Glossar'));
  document.body.append(launch, modal);
  const ordered = [...entries].sort((a, b) => a.term.localeCompare(b.term, 'de'));
  const normalize = s => s.toLocaleLowerCase('de').normalize('NFD').replace(/\p{M}/gu, '').replace(/ß/g, 'ss');
  const spellings = entry => [entry.term, ...(entry.aliases || [])];
  const searchNames = ordered.map(entry => spellings(entry).map(normalize));
  let trigger;
  const draw = (exact) => {
    const query = normalize(search.value.trim());
    const found = ordered.filter((entry, index) => exact ? entry.term === exact :
      searchNames[index].some(name => name.includes(query)));
    list.replaceChildren();
    for (const item of found) {
      const dt = make('dt', item.term), dd = make('dd', item.definition);
      if (item.context) dd.append(make('p', item.context));
      if (item.aliases?.length) dd.append(make('div', 'Auch genannt: ' + item.aliases.join(', '), 'ls-glossary-aliases'));
      list.append(dt, dd);
    }
    empty.hidden = Boolean(found.length);
  };
  function open(term, source) {
    trigger = source;
    search.value = term || '';
    draw(term);
    if (!modal.open) modal.showModal();
    search.focus();
  }
  search.addEventListener('input', () => draw());
  launch.addEventListener('click', () => open('', launch));
  function dismiss() {
    modal.close();
    if (trigger?.isConnected) trigger.focus();
  }
  close.addEventListener('click', dismiss);
  modal.addEventListener('keydown', event => {
    // The search input can consume Escape to clear its value in Chromium.
    if (event.key !== 'Escape' || event.isComposing) return;
    event.preventDefault();
    event.stopPropagation();
    dismiss();
  });
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const known = new Map(ordered.flatMap(entry =>
    spellings(entry).map(name => [name.toLocaleLowerCase('de'), entry.term])));
  const matches = new RegExp('(?<![\\p{L}\\p{N}])(' +
    [...known.keys()].sort((a, b) => b.length - a.length).map(esc).join('|') +
    ')(?![\\p{L}\\p{N}])', 'giu');
  const regions = '.assignment-frame,[data-case-prose],.source-document,.lesson-content p,.lesson-content li,.material-content p,main article p,main section p';
  const skip = 'a,button,.task-original-preview,input,textarea,select,option,summary,label,nav,header,footer,dialog,script,style,[contenteditable],.ls-glossary-inline,[aria-hidden="true"]';
  let pending = false;
  function decorate() {
    pending = false;
    observer.disconnect();
    const scopeOf = el => el.closest('.assignment-body') || document.body;
    const seen = new Map();
    const termsIn = scope => {
      if (!seen.has(scope)) seen.set(scope, new Set());
      return seen.get(scope);
    };
    document.querySelectorAll('.ls-glossary-inline').forEach(b => {
      if (b.closest('.task-original-preview')) b.remove();
      else termsIn(scopeOf(b)).add(b.dataset.term);
    });
    document.querySelectorAll(regions).forEach(region => {
      if (region.closest(skip) || region.closest('[hidden]')) return;
      const walker = document.createTreeWalker(region, NodeFilter.SHOW_TEXT, {
        acceptNode: node => node.parentElement.closest(skip) || node.parentElement.closest('[hidden]') ||
          node.parentElement.closest(regions) !== region ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT
      });
      const nodes = []; while (walker.nextNode()) nodes.push(walker.currentNode);
      nodes.forEach(node => {
        const used = termsIn(scopeOf(node.parentElement));
        const fragment = document.createDocumentFragment(); let end = 0;
        for (const match of node.data.matchAll(matches)) {
          const term = known.get(match[0].toLocaleLowerCase('de'));
          if (!term || used.has(term)) continue;
          const after = match.index + match[0].length;
          fragment.append(node.data.slice(end, after));
          const lookup = button(term + ' im Glossar nachschlagen', 'ls-glossary-inline');
          lookup.dataset.term = term;
          lookup.addEventListener('click', e => { e.stopPropagation(); open(term, lookup); });
          fragment.append(lookup); used.add(term); end = after;
        }
        if (end) { fragment.append(node.data.slice(end)); node.replaceWith(fragment); }
      });
    });
    observer.observe(document.body, {childList: true, subtree: true});
  }
  const observer = new MutationObserver(records => {
    if (!pending && records.some(r => !modal.contains(r.target))) {
      pending = true; requestAnimationFrame(decorate);
    }
  });
  decorate();
})();
