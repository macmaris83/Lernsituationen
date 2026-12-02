(() => {
  'use strict';
  const versionFile = new URL('../Paketversion.json',document.currentScript.src);
  let packageVersion = '';
  function showVersion(scope) {
    if (!packageVersion) return;
    for (const link of scope.querySelectorAll('footer a[data-editor-link],footer a.bfs-editor-link')) {
      if (link.parentElement.querySelector('[data-package-version]')) continue;
      const label = document.createElement('span');
      label.className = 'package-version';
      label.dataset.packageVersion = '';
      label.textContent = 'Version '+packageVersion;
      link.after(label);
    }
  }
  fetch(versionFile).then(response => response.ok ? response.json() : null).then(info => {
    if (typeof info?.version !== 'string') return;
    packageVersion = info.version;
    showVersion(document);
  }).catch(() => {});
  function applyChrome(root) {
    for (const heading of root.querySelectorAll('.navigation .nav-heading:not(.form20-nav)')) {
      if (heading.textContent.includes('Die acht Stationen der Lernsituation')) continue;
      heading.classList.add('form20-nav');
      for (const item of heading.children) item.dataset.form20OldNav = '';
      const group = document.createElement('div');
      const caption = document.createElement('div');caption.className = 'eyebrow';caption.textContent = 'Phasenübersicht';
      const title = document.createElement('strong');title.textContent = 'Die acht Stationen der Lernsituation';
      group.append(caption,title);heading.prepend(group);
    }
    for (const header of root.querySelectorAll('.gb-intro')) header.classList.add('card', 'hero');
    for (const chart of root.querySelectorAll('.orientation-competence-chart:not(.radar-readable)')) {
      const svg = chart.querySelector('svg[data-bac-net]');
      const weights = svg?.querySelector('[data-bac-weights]')?.getAttribute('data-bac-weights')?.split(' ').map(Number);
      if (weights?.length !== 5) continue;
      const ns = 'http://www.w3.org/2000/svg';
      const group = document.createElementNS(ns,'g');
      group.setAttribute('transform','translate(-34.516129032258 38.225806451613) scale(0.612903225806)');
      const point = (index,weight) => {
        const angle = (2 * index / 5 - .5) * Math.PI;
        const radius = 155 * weight / 6;
        return [350 + radius * Math.cos(angle),215 + radius * Math.sin(angle)];
      };
      function shape(tag,attrs) {
        const node = document.createElementNS(ns,tag);
        for (const [name,value] of Object.entries(attrs)) node.setAttribute(name,value);
        group.append(node);
      }
      const polygon = (values, attrs) => shape('polygon',{points:values.map((weight,index)=>point(index,weight).map(n=>n.toFixed(2)).join(',')).join(' '),...attrs});
      for (let weight = 1; weight <= 6; weight++) polygon(Array(5).fill(weight),{'data-level':weight,fill:'none',stroke:'#c8dce7'});
      for (let i=0;i<5;i++) {
        const [x2,y2] = point(i,6);
        shape('line',{class:'bac-axis',x1:350,y1:215,x2,y2,stroke:'#d2e3ea'});
      }
      polygon(weights,{'data-bac-weights':weights.join(' '),fill:'#afca0b','fill-opacity':'.27',stroke:'#009bd9','stroke-width':'2.5'});
      svg.querySelectorAll(':scope > :not(title):not(desc)').forEach(element=>element.remove());
      svg.setAttribute('viewBox','0 0 360 340');
      svg.append(group);
      chart.classList.add('radar-readable');
      const labels = [['f','Fachkompetenz'],['p','Personal','kompetenz'],['s','Sozial','kompetenz'],['m','Methoden','kompetenz'],['d','Medien','kompetenz']];
      for (const [position,...parts] of labels) {
        const label = document.createElement('span');
        label.className = 'radar-label radar-label-'+position;
        label.setAttribute('aria-hidden','true');
        for (const part of parts) {
          const line = document.createElement('span');line.textContent=part;label.append(line);
        }
        chart.append(label);
      }
    }
  }

  function setupTerms(source) {
    if (!source || source.hasAttribute('data-bfs-term-original')) return;
    const office = Boolean(source.closest('#page'));
    const cards = [...source.querySelectorAll('fieldset')].filter(card => card.querySelector('input[type="radio"]'));
    if (!cards.length) return;
    const entries = cards.map((card, index) => {
      const legend = card.querySelector('legend').cloneNode(true);
      legend.querySelectorAll('[data-bfs-xp],.point-badge,.task-point-value').forEach(node => node.remove());
      const term = legend.textContent.replace(/^\s*\d+\.\s*/,'').trim();
      const labels = [...card.querySelectorAll('label')].filter(label => label.querySelector('input[type=radio]'));
      const feedback = card.querySelector('.quiz-reply,.quiz-feedback');
      const right = String(card.dataset.right ?? card.dataset.answer ?? window.LESSON?.quiz0[index]?.k[0]);
      const id = card.dataset.cardId || card.id || 'begriff-'+index;
      const options = labels.map(label => ({input: label.querySelector('input'), text:label.textContent.trim()}));
      const optionId = option => option.input.value === right ? id : id + '-antwort-' + option.input.value;
      return {id, term, options, optionId, right, variants:options.filter(option => option.input.value === right).map(option => option.text),
        distractors:options.filter(option => option.input.value !== right).map(option => ({id:optionId(option),variants:[option.text]})),
        explanation:card.dataset.explain || card.dataset.feedback || window.LESSON?.quiz0[index]?.f || feedback?.textContent.trim() || '',
        link:card.querySelector('a[href*="ls-glossar.html"]')};
    });
    if (entries.some(entry => !entry.variants.length)) return;
    const context = source.closest('main');
    if (!office && context) context.classList.add('bfs-term-context');
    source.dataset.bfsTermOriginal = '';
    source.hidden = true;
    const root = document.createElement('div');
    root.id = 'begriffscheck-app';
    if (office) root.className = 'bfs-term-inline';
    if (office) {document.body.dataset.bfsOfficeCheck='';source.after(root);}
    else {
      document.body.dataset.bfsTerms = '';
      document.body.append(root);
    }
    const id = document.body.dataset.lsId || location.pathname;
    const key = 'bfs-form20-terms:' + location.pathname + ':' + id;
    const readonly = Boolean(window.GB?.readOnly) || cards.every(card => [...card.querySelectorAll('input')].every(input => input.disabled));
    const logo = new URL('assets/bbs1-aurich.svg',location.href);
    const title = document.querySelector('.gb-navcount')?.textContent || document.title;
    function selected(entry) {return entry.options.find(option => option.input.checked);}
    function load() {
      try {
        const old = JSON.parse(sessionStorage.getItem(key));
        if (old && entries.every((entry,index) => (old.state.results[index]?.latest?.selected || '') ===
          (selected(entry) ? entry.optionId(selected(entry)) : ''))) return old;
      } catch {}
      return null;
    }
    function save(envelope) {
      // The reference's detailed retry history stays in the current browser.
      // Its submitted choices still use the package's original Moodle SCORM bridge.
      const pending = entries.map((entry,index) => {
        const last = envelope.state.results[index].latest;
        if (!last) return null;
        return entry.options.find(item => entry.optionId(item) === last.selected) || null;
      });
      if (!office && window.GB?.saveCheck) {
        const previous = window.GB.getCheck() || Array(entries.length).fill(null);
        const choices = pending.map((option,index) => option ? Number(option.input.value) : previous[index]);
        if (choices.some((value,index) => value !== previous[index]) && !window.GB.saveCheck(choices)) return false;
        pending.forEach(option => { if (option) option.input.checked = true; });
      } else {
        for (const option of pending) {
          if (!option || option.input.checked) continue;
          option.input.checked = true;
          option.input.dispatchEvent(new Event('change',{bubbles:true}));
        }
      }
      try {sessionStorage.setItem(key,JSON.stringify(envelope));} catch {}
      return true;
    }
    function afterRender(index) {
      const entry = entries[index];
      const section = root.querySelector('#b-question-form');
      if (!section || !entry?.link) return;
      const link = entry.link.cloneNode(true);
      link.id = (entry.link.id || entry.id) + '-karte';
      const target = new URL(link.href);
      const from = new URL(target.searchParams.get('from') || location.href,location.href);
      if (!office) from.hash = link.id;
      else {from.hash='#fachbegriffscheck';from.searchParams.set('glossarStelle',link.id);}
      target.searchParams.set('from',from.pathname.split('/').pop()+from.search+from.hash);
      link.href = target;
      link.hidden = false;
      link.classList.add('bfs-glossary-link');
      section.append(link);
    }
    function icons() {
      const sources = [...document.querySelectorAll('.navigation .station-icon svg')];
      const nodes = [...root.querySelectorAll('.b-phase-node [data-lucide]')];
      nodes.forEach((node,index) => {
        if (sources[index]) node.replaceWith(sources[index].cloneNode(true));
      });
      const testIcon = root.querySelector('.b-test-point [data-lucide]');
      if (testIcon && sources[2]) testIcon.replaceWith(sources[2].cloneNode(true));
      showVersion(root);
    }
    window.BFS_MOUNT_TERMS(root,{id,title,terms:entries},{
      isHosted:true,readOnly:readonly, mode:'moodle',logo:'<img class="bbs1-header-logo" alt="BBS 1 Aurich" src="' + logo.href + '">',
      getReturnPage:() => window.BFS_TERM_ROUTE.origin(),
      validateReturnPage:page => window.BFS_TERM_ROUTE.allowed(page),
      load,save,reset:() => {
        if (office) source.querySelector('button[type=button]')?.click();
        else {
          const reset = document.getElementById('reset-quiz') || source.querySelector('[data-clear]');
          if (reset) reset.click();
          else if (window.GB?.saveCheck(Array(cards.length).fill(null))) {
            cards.forEach(card => card.querySelectorAll('input:checked').forEach(input => {input.checked=false;}));
          }
        }
      },
      initialResults:() => entries.map(entry => {
        const option = selected(entry);
        return option ? {correct:option.input.value === entry.right,certainty:'unsure',selected:entry.optionId(option),selectedText:option.text,source:'first'} : null;
      }),
      navigate(page) {
        if(window.BFS_TERM_ROUTE)return window.BFS_TERM_ROUTE.navigate(page);
        const next = new URL(location.href);
        if (office) {
          next.hash = page.replace(/\.html$/,'');
          location.href = next;
        } else {
          next.pathname = next.pathname.replace(/[^/]+$/,page);
          next.hash = '';
          location.href = next;
        }
        return true;
      },
      afterRender(index) {afterRender(index);icons();},
      pointsMarkup(points,earned,title) {
        const profile = window.SOZ_POINTS_UI;
        if (profile?.markup) return profile.markup(points,earned,title);
        return '<span class="point-badge">'+new Intl.NumberFormat('de-DE',{maximumFractionDigits:2}).format(points)+' XP</span>';
      },
      sharePoints(total,count,index) {
        const cents = Math.round(total*100);
        return (Math.floor(cents/count)+(index<cents%count?1:0))/100;
      },
      getGrade() {
        const points = office ? window.BFS_OFFICE_XP?.()?.points :
          window.BFS_LF06_GRADE?.(window.GB.snapshot()) ?? window.BFS_CURRENT_GRADE?.points;
        const actual = Number.isFinite(points) ? points : 0;
        return {points:actual,ready:actual>=100};
      }
    });
  }

  function ready() {
    const main = document.querySelector('#page') || document.body;
    function refresh() {
      applyChrome(document);
      setupTerms(document.getElementById('check') || document.querySelector('[data-exercise=m8], #quiz0 > form'));
    }
    new MutationObserver(refresh).observe(main,{childList:true,subtree:true});
    refresh();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',ready,{once:true});
  else ready();
})();
