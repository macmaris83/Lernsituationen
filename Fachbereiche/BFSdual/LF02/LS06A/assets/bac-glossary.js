/* The editable source text stays in its original element; decoration runs on the learner view. */
(() => {
  'use strict';
  const terms = [["vorgangskennzeichen","Vorgangskennzeichen"],["budgetauslastung","Budgetauslastung"],["restbudget","Restbudget"],["arbeitsmappe","Arbeitsmappe"],["zelladresse","Zelladresse"],["zellwert","Zellwert"],["formel","Formel"],["summe","SUMME"],["min","MIN"],["max","MAX"],["mittelwert","MITTELWERT"],["relativer-zellbezug","Relativer Zellbezug"],["absoluter-zellbezug","Absoluter Zellbezug"],["stichtag","Stichtag"],["sortieren","Sortieren"],["filtern","Filtern"],["rangfolge","Rangfolge"],["datenreihe","Datenreihe"],["druckbereich","Druckbereich"],["druckvorschau","Druckvorschau"],["kurz-001","####"],["kurz-002","#BEZUG!"],["kurz-003","#DIV/0!"],["kurz-004","#NAME?"],["kurz-005","#NV"],["kurz-006","#WERT!"],["kurz-007","#ZAHL!"],["kurz-008","()"],["kurz-009","*"],["kurz-010","+"],["kurz-011","-"],["kurz-012","/"],["kurz-013","Absteigend"],["kurz-014","Achsenbeschriftung"],["kurz-015","Achsenskalierung"],["kurz-016","Achsentitel"],["kurz-017","Aktive Zelle"],["kurz-018","Anzeigerundung"],["kurz-019","Arbeitsblatt"],["kurz-020","Arbeitsfassung"],["kurz-021","Argument"],["kurz-022","Aufsteigend"],["kurz-023","Ausfüllkästchen"],["kurz-024","Ausgabeumfang"],["kurz-025","Ausgangsdatum"],["kurz-026","Ausgangswert"],["kurz-027","Ausrichtung"],["kurz-028","Aussageziel"],["kurz-029","Auswertungszeitraum"],["kurz-030","AutoAnpassen"],["kurz-031","Automatische Berechnung"],["kurz-032","AutoSumme"],["kurz-033","Balkendiagramm"],["kurz-034","Bearbeitungsleiste"],["kurz-035","Bedingte Formatierung"],["kurz-036","Beobachtung"],["kurz-037","Bezugsgröße"],["kurz-038","Blattregister"],["kurz-039","Blattschutz"],["kurz-040","Buchhaltungsformat"],["kurz-041","Budget"],["kurz-042","CSV"],["kurz-043","Datenbeschriftung"],["kurz-044","Datenfeld"],["kurz-045","Datenpunkt"],["kurz-046","Datenquelle"],["kurz-047","Datensatz"],["kurz-048","Datumsfilter"],["kurz-049","Datumsformat"],["kurz-050","Dezimalstelle"],["kurz-051","Diagrammtitel"],["kurz-052","Diagrammtyp"],["kurz-053","Dollarzeichen"],["kurz-054","Doppelklick"],["kurz-055","Doppelpunkt"],["kurz-056","Drucktitel"],["kurz-057","Duplikat"],["kurz-058","Durchschnitt"],["kurz-059","Einfügen"],["kurz-060","Eingabezelle"],["kurz-061","Empfehlung"],["kurz-062","Ergebniszeile"],["kurz-063","Erklärung"],["kurz-064","Erledigungsdatum"],["kurz-065","Erweiterbarkeit"],["kurz-066","Excel-Tabelle"],["kurz-067","F4"],["kurz-068","Fehlerüberprüfung"],["kurz-069","Fettdruck"],["kurz-070","Formatierung"],["kurz-071","Formel auswerten"],["kurz-072","Formelkopie"],["kurz-073","Formelzelle"],["kurz-074","Frist"],["kurz-075","Fristdauer"],["kurz-076","Funktion"],["kurz-077","Funktionsassistent"],["kurz-078","Funktionsfähigkeit"],["kurz-079","Funktionsname"],["kurz-080","Funktionstest"],["kurz-081","Fußzeile"],["kurz-082","Fälligkeitsdatum"],["kurz-083","Füllfarbe"],["kurz-084","Gegenrechnung"],["kurz-085","Gemischter Zellbezug"],["kurz-086","Gesamtsumme"],["kurz-087","Geschäftsvorgang"],["kurz-088","Gesperrt"],["kurz-089","Gitternetzlinien"],["kurz-090","Gleichheitszeichen"],["kurz-091","Gleichrang"],["kurz-092","Grundwert"],["kurz-093","Heute fällig"],["kurz-094","Hochformat"],["kurz-095","Interne Ablagefrist"],["kurz-096","Kalendertage"],["kurz-097","Kategorie"],["kurz-098","Kategorienachse"],["kurz-099","Konsistenz"],["kurz-100","Kopfzeile"],["kurz-101","Kopieren"],["kurz-102","Kostenart"],["kurz-103","Kreisdiagramm"],["kurz-104","Kursiv"],["kurz-105","Leere Zelle"],["kurz-106","Legende"],["kurz-107","Lesbarkeit"],["kurz-108","Liniendiagramm"],["kurz-109","Markieren"],["kurz-110","Menüband"],["kurz-111","Namensfeld"],["kurz-112","Nettobetrag"],["kurz-113","Neuberechnung"],["kurz-114","Nullpunkt"],["kurz-115","Nullwert"],["kurz-116","Offener Vorgang"],["kurz-117","Operator"],["kurz-118","Originaldaten"],["kurz-119","Papierformat"],["kurz-120","PDF"],["kurz-121","Plausibilitätskontrolle"],["kurz-122","Postausgang"],["kurz-123","Posteingang"],["kurz-124","Priorität"],["kurz-125","Prozentformat"],["kurz-126","Prozentpunkt"],["kurz-127","Prozentsatz"],["kurz-128","Prozentwert"],["kurz-129","Prüfprotokoll"],["kurz-130","Punkt vor Strich"],["kurz-131","Querformat"],["kurz-132","Rahmenlinie"],["kurz-133","Rechtzeitig erledigt"],["kurz-134","Registerkarte"],["kurz-135","Reihenfolge der Rechenoperationen"],["kurz-136","Relative Veränderung"],["kurz-137","Resttage"],["kurz-138","Richtigkeit"],["kurz-139","RUNDEN"],["kurz-140","Schriftart"],["kurz-141","Schriftfarbe"],["kurz-142","Schriftgröße"],["kurz-143","Seitenrand"],["kurz-144","Seitenumbruch"],["kurz-145","Semikolon"],["kurz-146","Skalierung"],["kurz-147","Sortierkriterium"],["kurz-148","Spalte"],["kurz-149","Spaltenbreite"],["kurz-150","Spur zum Nachfolger"],["kurz-151","Spur zum Vorgänger"],["kurz-152","Standardformat"],["kurz-153","Status"],["kurz-154","Statusleiste"],["kurz-155","Strukturierter Tabellenbezug"],["kurz-156","Summenzeile"],["kurz-157","Säulendiagramm"],["kurz-158","Tabellenformatvorlage"],["kurz-159","Tausendertrennzeichen"],["kurz-160","TEILERGEBNIS"],["kurz-161","Termin"],["kurz-162","Testkopie"],["kurz-163","Textfilter"],["kurz-164","Textformat"],["kurz-165","Textumbruch"],["kurz-166","Uhrzeitformat"],["kurz-167","Umbruchvorschau"],["kurz-168","Unterstreichen"],["kurz-169","Verschlüsselung"],["kurz-170","Verspätet erledigt"],["kurz-171","Verständlichkeit"],["kurz-172","Veränderungsbetrag"],["kurz-173","Vollständigkeit"],["kurz-174","Vorgangsart"],["kurz-175","Vorgangsreferenz"],["kurz-176","WENNFEHLER"],["kurz-177","Werteachse"],["kurz-178","Wiederverwendbarkeit"],["kurz-179","Währungsformat"],["kurz-180","XLSX"],["kurz-181","Zahlenfilter"],["kurz-182","Zahlenformat"],["kurz-183","Zahlenformat Zahl"],["kurz-184","Zeile"],["kurz-185","Zeile/Spalte wechseln"],["kurz-186","Zeilenhöhe"],["kurz-187","Zeitreihe"],["kurz-188","Zellbereich"],["kurz-189","Zellbezug"],["kurz-190","Zelle"],["kurz-191","Zellen verbinden"],["kurz-192","Zirkelbezug"],["kurz-193","Zuständigkeit"],["kurz-194","Überfällig"],["kurz-195","Überschrift"]];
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
  const patterns = terms.filter(([,name])=>/[\p{L}\p{N}]/u.test(name)).map(([id,name]) => {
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
