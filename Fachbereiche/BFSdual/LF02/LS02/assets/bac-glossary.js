/* The editable source text stays in its original element; decoration runs on the learner view. */
(() => {
  'use strict';
  const terms = [["beduerfnis","Bedürfnis"],["bedarf","Bedarf"],["nachfrage","Nachfrage"],["b2b","B2B"],["fragetrichter","Fragetrichter"],["paraphrase","Paraphrase"],["muss-anforderung","Muss-Anforderung"],["produktmerkmal","Produktmerkmal"],["kundennutzen","Kundennutzen"],["kapitalbindung","Kapitalbindung"],["restbudget","Restbudget"],["einwand","Einwand"],["probeabschluss","Probeabschluss"],["kurz-001","Absatzrisiko"],["kurz-002","Abschlussfrage"],["kurz-003","Aktives Zuhören"],["kurz-004","Alternativfrage"],["kurz-005","Angebot"],["kurz-006","Annahme"],["kurz-007","B2C"],["kurz-008","Belegtechnik"],["kurz-009","Bestellmenge"],["kurz-010","Einkaufsbudget"],["kurz-011","Feedback"],["kurz-012","Kaufvertrag"],["kurz-013","Kundenanforderung"],["kurz-014","Lieferbedingung"],["kurz-015","Materialnummer"],["kurz-016","Metakognition"],["kurz-017","Mindestbestellmenge"],["kurz-018","MVN"],["kurz-019","Nettoverkaufspreis"],["kurz-020","Nonverbal"],["kurz-021","Nutzwertanalyse"],["kurz-022","Offene Frage"],["kurz-023","Originalstammdaten"],["kurz-024","Paraverbal"],["kurz-025","Perspektivübernahme"],["kurz-026","Produktspezifikation"],["kurz-027","Produktvorteil"],["kurz-028","Sortiment"],["kurz-029","Sortimentserweiterung"],["kurz-030","Verbal"],["kurz-031","Verkaufsorganisation"],["kurz-032","Vertriebsweg"],["kurz-033","Vorwand"],["kurz-034","Warenverfügbarkeit"],["kurz-035","Zahlungsziel"],["kurz-036","Zusatzverkauf"]];
  const base = new URL('../', document.currentScript.src);
  const lookup = new Map(terms);
  const relativePage = decodeURIComponent(location.pathname.slice(base.pathname.length));
  const office = Boolean(window.LESSON && document.querySelector('#page'));
  const regionSelector = '.source-document,.extra-task,.assignment-frame,.bac-task,[data-case-prose],#page>.card,.lesson-content>figure,body>main>article,body>main>section';
  const ignored = 'a,nav,fieldset,summary,button,input,textarea,select,header,footer,aside,.phase-materials,.bfs-term-entry,.gb-resources,[contenteditable="true"]';
  const esc = x => x.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
  // Source wording in the cases sometimes gives the example before naming the technical term.
  const caseExpressions = {
    'Kundenstammdaten':'geschäftlichen Kontaktdaten',
    'Kundenanfrage':'Anfrage des Stammkunden',
    'Bestellkosten':'Bearbeitungskosten',
    'Just-in-time':'Lieferung genau zum Bedarfstermin',
    'Lieferbarkeit':'lieferbar',
    'Selbstbedienung':'selbst finden und vergleichen',
    'Produktblatt':'Produktblätter(?:n)?',
    'Werbemittel':'Newsletter',
    'Werbeentwurf':'Werbeentwürfe(?:n)?'
  };
  const patterns = terms.map(([id,name]) => {
    // Exact terms and regular German noun/adjective endings. Keep the whole compound boundary.
    const words=name.replace(/\s*\([^)]*\)\s*$/, '').trim().split(/\s+/);
    const phrase=words.map(word=>esc(word)+(word.endsWith('e')?'(?:n|r|s|m)?':'(?:e|en|er|es|s|n)?')).join('\\s+');
    return [id,new RegExp('(^|[^\\p{L}\\p{N}])('+phrase+')(?![\\p{L}\\p{N}])','iu')];
  });
  const linkTarget = (id, anchor, link) => {
    const from = new URL(location);
    const ownTask=link.closest('[data-task-id]')?.getAttribute('data-task-id');
    if (office) from.searchParams.set('glossarStelle',anchor);
    else {
      from.hash=anchor;
      if(ownTask) from.searchParams.set('bfsTask',ownTask);
    }
    const target = new URL('ls-glossar.html',base);
    target.searchParams.set('from',relativePage+from.search+from.hash);
    if (from.searchParams.has('bfs-vorschau')) target.searchParams.set('bfs-vorschau','1');
    target.hash=id;
    return target;
  };
  const caseTerms = terms.filter(([,name])=>caseExpressions[name]).map(([id,name])=>[id,new RegExp('(^|[^\\p{L}\\p{N}])('+caseExpressions[name]+')(?![\\p{L}\\p{N}])','iu')]);
  function mark(link,id) {
    link.classList.add('bfs-inline-glossary');
    link.setAttribute('aria-haspopup','dialog');
    link.setAttribute('aria-label','Glossar: '+lookup.get(id));
  }
  function decorate(root) {
    for(const a of root.querySelectorAll('a[href*="ls-glossar.html"]')){
      const url = new URL(a.href);const id=decodeURIComponent(url.hash.slice(1));
      if(url.pathname===new URL('ls-glossar.html',base).pathname && lookup.has(id))mark(a,id);
    }
    const regions=[...root.querySelectorAll(regionSelector)];
    if (!regions.length && relativePage.startsWith('material/')) regions.push(root);
    for(const [position,region] of regions.entries()){
      const blockSelector='p,li,td,th,dd,h3,h4,figcaption';
      const used=new Set(Array.from(region.querySelectorAll('a.bfs-inline-glossary'),a=>decodeURIComponent(new URL(a.href).hash.slice(1))));
      for(const block of region.querySelectorAll(blockSelector)){
        if(block.closest(ignored) || (block.closest(regionSelector) && block.closest(regionSelector)!==region))continue;
        const walker=document.createTreeWalker(block,NodeFilter.SHOW_TEXT);
        const nodes=[];while(walker.nextNode())if(!walker.currentNode.parentElement.closest(ignored))nodes.push(walker.currentNode);
        let count=block.querySelectorAll('a.bfs-inline-glossary').length;
        for(const node of nodes){
          if(count>=2)break;
          const matches=[];
          for(const [id,exp] of (relativePage==='handlungssituation.html'?[...patterns,...caseTerms]:patterns)){
            if(used.has(id))continue;
            const match=exp.exec(node.data);
            if(match)matches.push({id,at:match.index+match[1].length,word:match[2]});
          }
          matches.sort((a,b)=>a.at-b.at||b.word.length-a.word.length);
          const selected=[];
          for(const m of matches){
            if(count>=2)break;
            if(used.has(m.id))continue;
            const prior=selected[selected.length-1];
            if(prior&&m.at<prior.at+prior.word.length)continue;
            selected.push(m);used.add(m.id);count++;
          }
          for(const m of selected.reverse()){
            const word=node.splitText(m.at);word.splitText(m.word.length);
            const a=document.createElement('a');
            a.id='bac-wort-'+(position+1)+'-'+m.id;
            word.before(a);a.append(word);a.href=linkTarget(m.id,a.id,a);mark(a,m.id);
          }
        }
      }
    }
  }
  function start() {
    const root = document.querySelector('#page,main');
    if(!root)return;
    decorate(root);

    // Glossarsuche in der Orientierung, auch für Begriffe ohne eigene Fundstelle.
    const tools = document.querySelector('footer .footer-utils');
    if (tools && (relativePage === 'index.html' || relativePage === '')) {
      const glossary = document.createElement('a');
      glossary.setAttribute('href','ls-glossar.html');
      glossary.className = 'bfs-search-glossary';
      const style = document.createElement('style');
      style.textContent = '@media (max-width: 500px){footer .footer-utils a.bfs-search-glossary{flex-basis:100%;justify-content:flex-end;min-height:32px}}';
      document.head.append(style);
      glossary.innerHTML = '<svg class="footer-action-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true" focusable="false"><circle cx="10" cy="10" r="6.5"/><path d="M15 15l6 6"/></svg><span>Glossar</span>';
      const showSearch = () => {
        if (office && !['','#index'].includes(location.hash)) glossary.remove();
        else if (!glossary.isConnected) tools.prepend(glossary);
      };
      showSearch();
      if (office) window.addEventListener('hashchange',showSearch);
    }
    // The hyperlink works on its own in a new tab or a webview without modal dialogs.
    let requested=office?new URL(location).searchParams.get('glossarStelle'):decodeURIComponent(location.hash.slice(1));
    function restoreSource() {
      if(!requested)return;
      const target=document.getElementById(requested);
      const link=target?.matches('a.bfs-inline-glossary')?target:target?.querySelector('a.bfs-inline-glossary');
      if(!link)return;
      for(let parent=link.parentElement;parent;parent=parent.parentElement)if(parent.tagName==='DETAILS')parent.open=true;
      requested=null;
      requestAnimationFrame(()=>{link.focus({preventScroll:true});link.scrollIntoView({block:'center'});});
    }
    restoreSource();
    // The office phase renderer replaces the page and focused tasks can move after initial load.
    let scheduled=false;
    new MutationObserver(changes=>{
      if(scheduled||!changes.some(c=>Array.from(c.addedNodes).some(n=>n.nodeType===1&&!n.matches('a.bfs-inline-glossary')&&(n.matches(regionSelector)||n.querySelector(regionSelector)))))return;
      scheduled=true;requestAnimationFrame(()=>{scheduled=false;decorate(root);restoreSource();});
    }).observe(root,{childList:true,subtree:true});
    if (office || !window.HTMLDialogElement?.prototype.showModal)return;
    const box=document.createElement('dialog');box.className='bfs-glossar-popup';
    box.setAttribute('aria-label','Fachbegriff nachschlagen');
    const frame=document.createElement('iframe');frame.title='Fachbegriff und Erklärung';box.append(frame);document.body.append(box);
    let opener;
    document.addEventListener('click',event=>{
      const link=event.target.closest?.('a.bfs-inline-glossary');
      if(!link||event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
      const url=new URL(link.href);
      if(url.origin!==location.origin||url.pathname!==new URL('ls-glossar.html',base).pathname||!lookup.has(decodeURIComponent(url.hash.slice(1))))return;
      event.preventDefault();opener=link;
      url.searchParams.set('eingebettet','1');
      if(new URL(location).searchParams.has('bfs-vorschau'))url.searchParams.set('bfs-vorschau','1');
      frame.src=url.href;box.showModal();
    },true);
    window.addEventListener('message',event=>{
      if(event.source===frame.contentWindow&&event.origin===location.origin&&event.data==='bfs-glossar-schliessen'&&box.open)box.close();
    });
    box.addEventListener('close',()=>{frame.removeAttribute('src');opener?.focus({preventScroll:true});});
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});
  else start();
})();
