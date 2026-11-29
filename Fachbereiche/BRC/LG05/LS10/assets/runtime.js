/* Tradiert: W1 only; existing task identities are retained. */
(()=>{'use strict';
const D=window.SOZPAED,C=window.SOZ_CONFIG||{},MEDIA=window.SOZ_MEDIA||{};
if(!D)return;
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const version=D.version,baseKey=`sozpaed:${D.id}:${version}`+(window.SOZ_PROGRESS?.learner?':student:'+encodeURIComponent(window.SOZ_PROGRESS.learner):':preview'),key=(window.SOZ_TEACHER_VIEW?.active?'teacher:':'')+baseKey,settingKey=baseKey+':settings:'+(C.packageRevision||'base')+':'+location.pathname.replace(/[^/]+$/,''),labels=['','Tradiert'];
const blank=()=>({schema:1,lesson:D.id,version,assessments:{},work:{},feedback:'',nextGoal:''});
let state=blank(),settings={mode:1,allowStudentMode:false,moodle:{},media:{},overrides:{},...C},storageOK=true;
function migratePreviousSettings(){
 if(!document.body.dataset.teacher||!C.previousPackageRevision||localStorage.getItem(settingKey))return null;
 const prefix=baseKey+':settings:'+C.previousPackageRevision+':',directory=location.pathname.replace(/[^/]+$/,'');
 let raw=localStorage.getItem(prefix+directory);
 if(!raw){
  // Moodle changes only its content revision when the same SCORM activity is updated.
  // Migrate solely within the same Moodle context, lesson, and subdirectory.
  const parseDir=value=>{const m=value.match(/^(.*\/mod_scorm\/content\/)(\d+)(\/.*)$/);return m?{family:m[1]+'*'+m[3],revision:Number(m[2])}:null;};
  const current=parseDir(directory);let best=-1;
  if(current)for(let i=0;i<localStorage.length;i++){
   const candidate=localStorage.key(i);if(!candidate?.startsWith(prefix))continue;
   const parsed=parseDir(candidate.slice(prefix.length));
   if(parsed&&parsed.family===current.family&&parsed.revision<=current.revision&&parsed.revision>best){best=parsed.revision;raw=localStorage.getItem(candidate);}
  }
 }
 if(!raw)return null;
 const previous=JSON.parse(raw);if(!previous||typeof previous!=='object')return null;
 const overrides={...(previous.overrides||{})},parser=new DOMParser();
 if(typeof overrides['index.html']==='string'){
  const doc=parser.parseFromString('<div>'+overrides['index.html']+'</div>','text/html');
  doc.querySelectorAll('.microchecks').forEach(e=>e.remove());overrides['index.html']=doc.body.firstElementChild.innerHTML;
 }
 if(typeof overrides['handlungssituation.html']==='string'){
  const doc=parser.parseFromString('<div>'+overrides['handlungssituation.html']+'</div>','text/html');
  const latest=parser.parseFromString('<div>'+D.pages['handlungssituation.html']+'</div>','text/html');
  const oldQuiz=doc.querySelector('.microchecks'),newQuiz=latest.querySelector('.microchecks');
  if(newQuiz){if(oldQuiz)oldQuiz.replaceWith(newQuiz);else doc.body.firstElementChild.append(newQuiz);}
  overrides['handlungssituation.html']=doc.body.firstElementChild.innerHTML;
 }
 const migrated={...previous,overrides,packageRevision:C.packageRevision,previousPackageRevision:C.previousPackageRevision};
 localStorage.setItem(settingKey,JSON.stringify(migrated));return migrated;
}

try{const x=localStorage.getItem(key);if(x)state=validateState(JSON.parse(x));const saved=JSON.parse(localStorage.getItem(settingKey)||'null')||migratePreviousSettings();if(saved)settings={...settings,...saved};}catch(e){storageOK=false;}
if(window.SOZ_PROGRESS&&!document.body.dataset.teacher){settings.mode=window.SOZ_PROGRESS.initialMode;const a=window.SOZ_PROGRESS.read().a;if(a){state.assessments=a.assessments;state.feedback=a.feedback;state.nextGoal=a.nextGoal;}}
function normalizeSinglePathSettings(){settings.mode=1;settings.allowStudentMode=false;settings.learningPaths={1:{label:'Tradiert'}};for(const [page,html]of Object.entries(settings.overrides||{})){if(!Object.prototype.hasOwnProperty.call(D.pages,page))delete settings.overrides[page];else if(typeof html==='string')settings.overrides[page]=window.SOZ_PROGRESS_CORE.singlePathHTML(html);}}
normalizeSinglePathSettings();
function validateState(s){if(!s||s.schema!==1||s.lesson!==D.id||s.version!==version)throw Error('Diese Datei gehört zu einer anderen Lernsituation oder Version.');const out=blank();for(const c of D.competencies){const a=s.assessments?.[c.id]||{};for(const f of ['after'])if(a[f]!==undefined&&a[f]!==null&&(!Number.isInteger(a[f])||a[f]<1||a[f]>5))throw Error('Es sind nur Werte von 1 bis 5 oder leere Werte zulässig.');out.assessments[c.id]={after:a.after??null,evidence:String(a.evidence||'').slice(0,20000)};}if(!s.work||typeof s.work==='object'){for(const [k,v]of Object.entries(s.work||{}))if(typeof v==='string'||typeof v==='boolean')out.work[k]=v;}out.feedback=String(s.feedback||'').slice(0,20000);out.nextGoal=String(s.nextGoal||'').slice(0,20000);return out;}
function status(text){$$('[data-save-message]').forEach(e=>e.textContent=text);}
function assessmentStatus(){const p=window.SOZ_PROGRESS;if(p?.kind==='moodle')return p.readOnly?'Ansichtsmodus: Gespeicherte Angaben sind schreibgeschützt.':p.storageMessage;return storageOK?'Auf diesem Gerät im Browser gespeichert.':'Speichern im Browser ist gesperrt.';}
function save(){if(window.SOZ_PROGRESS?.readOnly){status(assessmentStatus());return false;}try{localStorage.setItem(key,JSON.stringify(state));storageOK=true;}catch{storageOK=false;}const p=window.SOZ_PROGRESS;if(p&&!document.body.dataset.teacher){const next=p.read();next.a={assessments:state.assessments,feedback:state.feedback,nextGoal:state.nextGoal};const ok=p.write(next);status(assessmentStatus());return ok;}status(assessmentStatus());return storageOK;}
function saveSettings(){normalizeSinglePathSettings();try{localStorage.setItem(settingKey,JSON.stringify(settings));}catch(e){}window.SOZ_ACTIVE_CONFIG=settings;}
function safeURL(s){try{const u=new URL(s);return /^https?:$/.test(u.protocol)?u.href:'';}catch{return '';}}
function modes(){return [1];}
function setMode(mode,store=true){settings.learningPaths={1:{label:'Tradiert'}};settings.allowStudentMode=false;mode=1;settings.mode=mode;document.body.dataset.mode=mode;$$('[data-mode-panel]').forEach(e=>e.hidden=Number(e.dataset.modePanel)!==mode);$$('[data-mode-label]').forEach(e=>e.textContent='Tradiert');$$('[data-student-mode]').forEach(e=>{e.innerHTML='<option value="1">Tradiert</option>';e.value='1';e.parentElement.hidden=true;});if(store)saveSettings();if(!document.body.dataset.teacher)window.SOZ_PROGRESS?.setMode(mode);}
const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function options(value){return `<option value="">Noch offen</option>`+[1,2,3,4,5].map(n=>`<option value="${n}"${n===value?' selected':''}>${n}</option>`).join('');}
function assessmentUI(root){root.innerHTML=`<section class="card assessment-final"><h2>Mein Kompetenzcheck nach der Lernsituation</h2><p>Schätze dich nach dieser Lernsituation anhand der fünf Kompetenzbeschreibungen ein. Noch nicht beurteilbare Werte bleiben offen.</p><p class="assessment-note"><b>1</b> = noch nicht · <b>2</b> = mit deutlicher Unterstützung · <b>3</b> = teilweise / mit Hilfen · <b>4</b> = selbstständig und sicher · <b>5</b> = sicher, begründet und übertragbar.</p><div class="weight-radar assessment-radar" data-radar></div><p>Das Netz zeigt deine Einschätzung nach der Lernsituation. Offene Werte werden nicht als Null dargestellt. Ergänze zu deinen Werten einen kurzen Arbeitsbeleg.</p><div class="table-scroll"><table class="check-table"><thead><tr><th>Kompetenz / Beschreibung</th><th>Wert · 1–5</th><th>Mein konkreter Beleg</th></tr></thead><tbody>${D.competencies.map(c=>{const a=state.assessments[c.id]||{};return `<tr><th scope="row">${escape(c.label)}<br><small>${escape(c.id)}</small><p style="font-weight:400">${escape(c.statement)}</p></th><td><select aria-label="${c.id} Einschätzung nach der LS" data-assess="after" data-comp="${c.id}">${options(a.after)}</select></td><td><textarea maxlength="255" aria-label="${c.id} Beleg" data-assess="evidence" data-comp="${c.id}">${escape(a.evidence||'')}</textarea><small>Kurzer Beleg · höchstens 255 Zeichen</small><small data-evidence-warning="${c.id}"></small></td></tr>`}).join('')}</tbody></table></div><details class="feedback"><summary>Fremdfeedback getrennt dokumentieren</summary><p>Rückmeldung, gebende Person und Datum:</p><textarea maxlength="255" data-extra="feedback" aria-label="Fremdfeedback">${escape(state.feedback)}</textarea><small>Höchstens 255 Zeichen</small></details><label>Nächster persönlicher Lernschritt<textarea maxlength="255" data-extra="nextGoal">${escape(state.nextGoal)}</textarea><small>Höchstens 255 Zeichen</small></label><div class="assessment-controls no-print"><button data-reset-state>Diese LS zurücksetzen</button><button data-retry-assessment>Erneut in Moodle speichern</button></div><p data-save-message class="save-message" role="status" aria-live="polite"></p><p class="muted" data-assessment-storage-note></p></section>`;
const readOnly=!!window.SOZ_PROGRESS?.readOnly;
$$('[data-assess],[data-extra],[data-reset-state],[data-retry-assessment]',root).forEach(e=>e.disabled=readOnly);
$$('[data-assess]',root).forEach(e=>e.addEventListener('input',()=>{const id=e.dataset.comp;const a=state.assessments[id]||(state.assessments[id]={after:null,evidence:''});a[e.dataset.assess]=e.dataset.assess==='evidence'?e.value:e.value===''?null:Number(e.value);save();drawRadars();}));
$$('[data-extra]',root).forEach(e=>e.addEventListener('input',()=>{state[e.dataset.extra]=e.value;save();}));
$('[data-reset-state]',root)?.addEventListener('click',()=>{if(confirm('Alle eigenen Eingaben und Aufgabenhaken dieser Lernsituation zurücksetzen?')){const p=window.SOZ_PROGRESS;if(p&&!p.reset()){status(p.storageMessage);return;}state=blank();try{localStorage.setItem(key,JSON.stringify(state));}catch{}location.reload();}});
$('[data-retry-assessment]',root)?.addEventListener('click',save);
const moodle=window.SOZ_PROGRESS?.kind==='moodle';$('[data-retry-assessment]',root).hidden=!moodle;
$('[data-assessment-storage-note]',root).textContent=moodle?'Deine Einschätzungen, Belege und Reflexionstexte werden in deinem Moodle-Versuch gespeichert und sind für die Lehrkraft im SCORM-Bericht einsehbar. Die Selbsteinschätzung wird nicht benotet.':'Lokale Vorschau: Deine Angaben werden nur in diesem Browser gespeichert. Öffne das Lernpaket in Moodle, um sie in deinem Schülerkonto zu speichern.';
}
function drawRadars(){const cx=350,cy=215,r=155,labels=['Fachkompetenz','Personalkompetenz','Sozialkompetenz','Methodenkompetenz','Medienkompetenz'];let grid='',data='';const pt=(i,v)=>{const a=(i*72-90)*Math.PI/180;return [cx+Math.cos(a)*r*v/5,cy+Math.sin(a)*r*v/5];};
for(let v=1;v<=5;v++)grid+=`<polygon points="${D.competencies.map((_,i)=>pt(i,v).join(',')).join(' ')}" fill="none" stroke="#c8dce7"/>`;
D.competencies.forEach((c,i)=>{const p=pt(i,5),t=pt(i,6.2875);grid+=`<line x1="${cx}" y1="${cy}" x2="${p[0]}" y2="${p[1]}" stroke="#d2e3ea"/><text x="${t[0]}" y="${t[1]}" text-anchor="middle" dominant-baseline="middle" fill="#173a63" font-size="15">${escape(labels[i]||c.label)}</text>`;});
const vs=D.competencies.map(c=>state.assessments[c.id]?.after??null);
if(vs.every(v=>v!==null))data+=`<polygon class="weight-polygon" points="${vs.map((v,i)=>pt(i,v).join(',')).join(' ')}" fill="#afca0b" fill-opacity=".27" stroke="#009bd9" stroke-width="2.5"/>`;
else for(let i=0;i<vs.length;i++){const j=(i+1)%vs.length;if(vs[i]!==null&&vs[j]!==null){const a=pt(i,vs[i]),b=pt(j,vs[j]);data+=`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="#009bd9" stroke-width="2.5"/>`;}}
vs.forEach((v,i)=>{if(v!==null){const p=pt(i,v);data+=`<circle cx="${p[0]}" cy="${p[1]}" r="4.5" fill="white" stroke="#009bd9" stroke-width="2"/>`;}});
for(let v=1;v<=5;v++)grid+=`<text x="357" y="${cy-r*v/5+4}" font-size="11" fill="#617988">${v}</text>`;
const desc=D.competencies.map((c,i)=>c.label+': '+(vs[i]===null?'noch offen':vs[i]+' von 5')).join('; ');
$$('[data-radar]').forEach(e=>e.innerHTML=`<svg viewBox="0 0 700 435" role="img" aria-label="Kompetenznetz nach der Lernsituation"><title>Meine Selbsteinschätzung nach der Lernsituation</title><desc>${escape(desc)}</desc>${grid}${data}</svg>`);
$$('[data-evidence-warning]').forEach(e=>{const a=state.assessments[e.dataset.evidenceWarning]||{};e.textContent=a.after&&!String(a.evidence||'').trim()?'Bitte noch einen Arbeitsbeleg ergänzen.':'';});}
function blobDownload(blob,name){const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);}
function mediaHTML(m){const src=m.src;if(!src||!(/^(assets\/|data:image\/(png|jpeg|webp|gif);base64,)/.test(src)))return '';let picture;if(m.crop&&m.crop.length===4){const [x,y,w,h]=m.crop;picture=`<div class="photo-viewport" style="aspect-ratio:${w}/${h}"><img src="${escape(src)}" alt="${escape(m.alt||m.label||'BioCasa')}" style="width:${m.sourceWidth/w*100}%;left:${-x/w*100}%;top:${-y/h*100}%"></div>`;}else picture=`<img src="${escape(src)}" alt="${escape(m.alt||m.label||'BioCasa')}">`;return picture+(m.caption?`<figcaption>${escape(m.caption)}</figcaption>`:'');}
function renderMedia(){for(const el of $$('[data-media-key]')){const k=el.dataset.mediaKey;const base=MEDIA.slots?.[k]||{},override=settings.media?.[k]||{};const m={...base,...override};if(override.src)m.crop=null;el.innerHTML=mediaHTML(m);}}
function bindMoodle(){for(const e of $$('[data-moodle-action]')){const url=safeURL(settings.moodle?.[e.dataset.moodleAction]||'');if(url){const a=document.createElement('a');a.href=url;a.className='button';a.target='_blank';a.rel='noopener';a.textContent=e.dataset.moodleAction==='reflection-submit'?'Persönliche Reflexion abgeben':'Überarbeitetes Produkt abgeben';e.replaceChildren(a);} }}
function bindWork(){const page=document.body.dataset.page;$$('input[data-work-surface],textarea[data-work-surface],[contenteditable=true][data-work-surface]').forEach((e,i)=>{const chapter=e.closest('[data-print-source]'),sourcePage=chapter?.dataset.printSource||page,number=chapter?[...chapter.querySelectorAll('input[data-work-surface],textarea[data-work-surface],[contenteditable=true][data-work-surface]')].indexOf(e):i;const k=sourcePage+':'+(e.dataset.workId||number);if(k in state.work){if(e.type==='checkbox')e.checked=state.work[k];else if(e.hasAttribute('contenteditable'))e.textContent=state.work[k];else e.value=state.work[k];}e.addEventListener('input',()=>{state.work[k]=e.type==='checkbox'?e.checked:e.hasAttribute('contenteditable')?e.textContent:e.value;save();});});}
async function loadScript(src){if($(`script[src="${src}"]`))return;await new Promise((ok,no)=>{const e=document.createElement('script');e.src=src;e.onload=ok;e.onerror=no;document.head.append(e);});}
function decorateDocumentPDF(){
 const links=[...document.querySelectorAll('.footer-utils a[href]')].filter(a=>a.hasAttribute('data-document-pdf')||a.getAttribute('href').split('?')[0]==='druckansicht.html'||(/^pdf\//i.test(a.getAttribute('href'))&&/Gesamtdruck|Gesamtdokument/i.test(a.getAttribute('href'))));
 for(const a of links){a.dataset.documentPdf='';a.href='druckansicht.html';a.removeAttribute('target');a.removeAttribute('download');a.innerHTML="<svg class=\"document-print-icon\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.7\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><path d=\"M6 8V3h12v5M6 17H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2\"/><path d=\"M6 14h12v7H6zM18 11h.01\"/></svg><span class=\"document-pdf-label\">Gesamtdokument als PDF</span>";a.title='Gesamtes Dokument auf A4 drucken oder als PDF speichern';a.setAttribute('aria-label','Gesamtdokument als PDF öffnen und drucken');}
 for(const a of document.querySelectorAll('.footer-utils a[href="lehrkraft.html"]')){a.innerHTML="<svg class=\"editor-settings-icon\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.7\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\"><path d=\"m9 3-1 3-3 1-2 3 2 2-1 3 2 3 3-1 2 2h3l1-3 3-1 2-3-2-2 1-3-2-3-3 1-2-2z\"/><circle cx=\"12\" cy=\"11\" r=\"3\"/></svg><span>Editor</span>";a.setAttribute('aria-label','Editor öffnen');a.title='Editor öffnen';}
 window.SOZ_DOCUMENT_PDF={makeLink(compact=false){const original=links[0];if(!original)return null;const a=original.cloneNode(true);a.className='button document-pdf-link'+(compact?' document-pdf-compact':'');if(compact)a.querySelector('.document-pdf-label')?.remove();a.setAttribute('aria-label','Gesamtdokument als PDF öffnen und drucken');return a;}};
}
function phaseWorkbook(){const phase=document.body.dataset.page?.replace('.html','');if(!['informieren','planen','entscheiden','durchfuehren','bewerten','reflektieren'].includes(phase)||document.body.dataset.teacher)return null;const mode=D.workbooks?Number(settings.mode)||1:1;if(window.SOZ_PROGRESS_CORE?.blockedBy(window.SOZ_PROGRESS.read(),window.SOZ_PROGRESS_META,document.body.dataset.page,mode))return null;return {phase,mode,file:'pdf/GoodNotes_Phase_'+phase+'_W'+mode+'.pdf'};}
function formatReadingProse(){for(const p of document.querySelectorAll('.lesson-content p')){if(p.textContent.trim().length<220||p.closest('.assignment-frame,.focus-competence,.quiz-check,.microchecks,table,nav,.assessment-controls,.moodle-action'))continue;p.classList.add('reading-prose');}}
function placeWorkbookImport(){const primary=document.querySelector('.main>.tools-bar>[data-share-workbook]');if(!primary||document.querySelector('.phase-workbook-import'))return;const metas=[...document.querySelectorAll('.lesson-content .phase-meta')];if(!metas.length)return;metas.forEach((meta,index)=>{const frame=document.createElement('div');frame.className='tools-bar phase-workbook-import no-print';const button=index===0?primary:primary.cloneNode(true);frame.append(button);meta.after(frame);});}
function configureWorkbookImport(){const enabled=['informieren.html','planen.html','entscheiden.html','durchfuehren.html','bewerten.html','reflektieren.html'].includes(document.body.dataset.page)&&!document.body.dataset.teacher;for(const e of document.querySelectorAll('[data-share-workbook],.workbook-link')){if(!enabled)e.remove();else if(e.matches('a')){const mode=D.workbooks?Number(settings.mode)||1:1;e.href='pdf/GoodNotes_Phase_'+document.body.dataset.page.replace('.html','')+'_W'+mode+'.pdf';}}if(enabled)placeWorkbookImport();for(const bar of document.querySelectorAll('.tools-bar'))if(![...bar.children].some(e=>!e.hidden&&getComputedStyle(e).display!=='none'))bar.remove();}
async function shareWorkbook(){const current=phaseWorkbook();if(!current)return;const {phase,mode,file}=current;try{await loadScript('goodnotes-phase-'+phase+'-W'+mode+'.js');const bin=atob(window.GOODNOTES_PHASES[phase+':'+mode]);const bytes=Uint8Array.from(bin,c=>c.charCodeAt(0));const f=new File([bytes],file.split('/').pop(),{type:'application/pdf'});if(navigator.canShare?.({files:[f]})){await navigator.share({files:[f],title:'Arbeitsheft · '+D.id+' · '+D.pageTitles[phase+'.html']});}else blobDownload(f,f.name);}catch(e){if(e.name!=='AbortError')window.open(file,'_blank');}}
function bindProgress(){window.SOZ_PROGRESS?.render();}


function numberVisibleTasks(){const K=window.SOZ_PROGRESS_CORE;if(!K?.taskNumbers)return;const numbers=K.taskNumbers(D,new DOMParser(),settings.overrides);for(const card of document.querySelectorAll('.assignment-frame')){const n=numbers[card.dataset.taskId];if(!n)continue;card.dataset.taskNumber=n;const number=card.querySelector('.assignment-number');if(number){number.textContent=n;number.setAttribute('aria-label','Aufgabe '+n);}card.querySelector('[data-task-complete]')?.setAttribute('aria-label','Aufgabe '+n+' als erledigt markieren');}}


function bindCompetenceFeedback(){
 const form=document.getElementById('competence-feedback');if(!form||form.dataset.bound)return;
 form.dataset.bound='true';
 const message=form.querySelector('#feedback-status');
 const submit=form.querySelector('button[type="submit"]');
 if(submit){submit.classList.remove('micro-check-button');submit.classList.add('button');}
 const readOnly=!!window.SOZ_PROGRESS?.readOnly;
 D.competencies.forEach((c,i)=>{
  const a=state.assessments[c.id]||{};
  for(const input of form.querySelectorAll('input[name="c'+i+'"]')){input.checked=Number(input.value)===a.after;input.disabled=readOnly;}
  const evidence=form.elements.namedItem('e'+i);if(evidence){evidence.value=a.evidence||'';evidence.maxLength=255;evidence.required=true;evidence.disabled=readOnly;}
 });
 if(submit)submit.disabled=readOnly;
 if(message){message.setAttribute('aria-live','polite');message.textContent=readOnly?'Ansichtsmodus: Gespeicherte Angaben können hier gelesen werden.':Object.values(state.assessments).some(a=>a.after)?'Gespeicherte Selbsteinschätzung geladen.':'';}
 form.addEventListener('submit',event=>{
  event.preventDefault();if(readOnly||!form.reportValidity())return;
  const next={};
  for(let i=0;i<D.competencies.length;i++){
   const selected=form.querySelector('input[name="c'+i+'"]:checked');
   const evidence=String(form.elements.namedItem('e'+i)?.value||'').trim();
   const value=Number(selected?.value);
   if(!Number.isInteger(value)||value<1||value>5||!evidence){if(message)message.textContent='Bitte alle fünf Kompetenzen bewerten und jeweils einen konkreten Beleg ergänzen.';return;}
   next[D.competencies[i].id]={after:value,evidence:evidence.slice(0,255)};
  }
  state.assessments=next;
  const ok=save();
  if(message)message.textContent=ok?(window.SOZ_PROGRESS?.kind==='moodle'?'Selbsteinschätzung in Moodle gespeichert.':'Selbsteinschätzung in diesem Browser gespeichert.'):'Speichern fehlgeschlagen. Deine Eingaben bleiben sichtbar. Bitte erneut versuchen. '+(window.SOZ_PROGRESS?.storageMessage||'');
  drawRadars();
 });
}

function removeTaskAIHints(root){
 if(!root)return;
 for(const e of root.querySelectorAll('.phase-instructions')){const walker=document.createTreeWalker(e,NodeFilter.SHOW_TEXT),nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);for(const n of nodes)n.nodeValue=n.nodeValue.replace(/Ohne KI(?:\s*\([^)]*\))? bearbeiten\.\s*/gi,'');if(!e.textContent.trim())e.remove();}
 for(const p of [...root.querySelectorAll('.assignment-body p')]){const text=p.textContent.replace(/\s+/g,' ').trim();if(!/\b(?:KI|AIS)\b/i.test(text))continue;if(/^(?:Optional|Optionaler)\b/i.test(text)){p.remove();continue;}
  const walker=document.createTreeWalker(p,NodeFilter.SHOW_TEXT),nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);for(const n of nodes)n.nodeValue=n.nodeValue.replace(/\s*(?:Der |Die )?(?:(?:KI-Lernassistent|KI-Lernhilfe|KI-Assistent)\b|AIS:).*$/i,'').replace(/;\s*sie wird nicht durch die KI-Lernhilfe AIS ersetzt\./i,'.');
 }
}

function normalizeTaskLayout(root){
 removeTaskAIHints(root);
 if(!root)return;
 const verbs='(?:Beziehen|Definieren|Deuten|Ergänzen|Erschließen|Füllen|Fügen|Halten|Holen|Ist|Legen|Machen|Markieren|Nennen|Notieren|Optional|Optionaler|Protokollieren|Rechnen|Runden|Schätzen|Schließen|Spielen|Stimmen|Stützen|Testen|Tragen|Trennen|Überarbeiten|Übernehmen|Vergeben|Verknüpfen|Vermeiden|Verwenden|Wie|Analysieren|Arbeiten|Beachten|Begründen|Benennen|Berechnen|Beschreiben|Berücksichtigen|Beurteilen|Bewerten|Dokumentieren|Entscheiden|Entwickeln|Erläutern|Ermitteln|Erstellen|Formulieren|Klären|Kontrollieren|Leiten|Nutzen|Ordnen|Planen|Prüfen|Skizzieren|Stellen|Unterscheiden|Vergleichen|Weisen|Zeigen)';
 const sentence=new RegExp('([.!?])\\s+((?:<strong\\b[^>]*>)?'+verbs+'\\b)','gi');
 for(const body of root.querySelectorAll('.assignment-body')){
  for(const book of [...body.querySelectorAll('.book-line')]){const time=body.querySelector(':scope > [data-time-ui]');body.insertBefore(book,time||null);}
  for(const p of [...body.querySelectorAll(':scope > p')]){
   let markup=p.innerHTML.replace(/\s+(?=<strong\b[^>]*class=["']operator["'])/gi,'\u0000').replace(sentence,'$1\u0000$2');
   const parts=markup.split('\u0000').filter(v=>v.trim());if(parts.length<2)continue;
   const nodes=parts.map((part,i)=>{const clone=p.cloneNode(false);if(i){for(const attr of [...clone.attributes])if(attr.name.startsWith('data-'))clone.removeAttribute(attr.name);clone.classList.add('assignment-subtask');}clone.innerHTML=part;return clone;});p.replaceWith(...nodes);
  }
 }
}
function boldMissingOperators(root){
 const verbs='Gegenüberstellen|Berücksichtigen|Herausarbeiten|Identifizieren|Interpretieren|Präzisieren|Protokollieren|Zusammenfassen|Dokumentieren|Kontrollieren|Unterscheiden|Kennzeichnen|Organisieren|Priorisieren|Überarbeiten|Analysieren|Aufbereiten|Beschreiben|Diskutieren|Entscheiden|Erschließen|Formulieren|Realisieren|Vergleichen|Beurteilen|Darstellen|Definieren|Entwickeln|Festhalten|Simulieren|Skizzieren|Übernehmen|Überprüfen|Übertragen|Verknüpfen|Auswerten|Begründen|Berechnen|Einordnen|Erläutern|Ermitteln|Erstellen|Gestalten|Markieren|Schließen|Vermeiden|Verwenden|Verteilen|Verfassen|Arbeiten|Anwenden|Behaupten|Behalten|Beachten|Bitten|Benennen|Bewerten|Beziehen|Ergänzen|Erklären|Erörtern|Notieren|Schätzen|Tauschen|Vergeben|Zeichnen|Zuordnen|Rechnen|Spielen|Stellen|Stimmen|Stützen|Treffen|Trennen|Buchen|Deuten|Führen|Füllen|Halten|Klären|Leiten|Machen|Nennen|Nutzen|Ordnen|Planen|Passen|Prüfen|Runden|Testen|Tragen|Wenden|Werten|Weisen|Zeigen|Fügen|Holen|Lesen|Legen';
 const expression=new RegExp('(^|[^A-Za-zÄÖÜäöüß0-9_])('+verbs+')(?=\\s+Sie\\b)','gi');
 for(const body of root.querySelectorAll('.assignment-body')){
  const walker=document.createTreeWalker(body,NodeFilter.SHOW_TEXT);const nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);
  for(const node of nodes){if(node.parentElement?.closest('strong,script,style,svg,.book-line,[data-time-ui]'))continue;
   const text=node.nodeValue;expression.lastIndex=0;let match,last=0;const frag=document.createDocumentFragment();
   while((match=expression.exec(text))){frag.append(document.createTextNode(text.slice(last,match.index)+match[1]));const strong=document.createElement('strong');strong.className='operator operator-inline';strong.textContent=match[2];frag.append(strong);last=match.index+match[0].length;}
   if(last){frag.append(document.createTextNode(text.slice(last)));node.replaceWith(frag);}
  }
 }
}

window.SOZ_TASK_LAYOUT={normalize:root=>{normalizeTaskLayout(root);boldMissingOperators(root)}};

function start(){const page=document.body.dataset.page;const content=$('.lesson-content');if(settings.overrides?.[page]&&content&&!document.body.dataset.teacher)content.innerHTML=settings.overrides[page];normalizeTaskLayout(content);boldMissingOperators(content);if(page==='reflektieren.html'&&content&&!content.querySelector('[data-assessment-widget]')){const w=document.createElement('div');w.id='kompetenzcheck';w.dataset.assessmentWidget='';content.append(w);}if(page==='reflektieren.html')content?.querySelectorAll('a[href="feedback.html"]').forEach(a=>{a.href='#kompetenzcheck';a.textContent='Kompetenzselbsteinschätzung und Netzdiagramm';});if(page==='druckansicht.html'&&$('[data-print-content]')){const out=$('[data-print-content]');out.innerHTML=D.printOrder.map(name=>`<article class="print-chapter" data-print-source="${name}"><header class="print-heading">LS ${D.id} · ${escape(D.pageTitles[name])}</header>${settings.overrides?.[name]||D.pages[name]||''}</article>`).join('');$$('[data-delayed-material]',out).forEach(e=>e.hidden=true);if(new URLSearchParams(location.search).get('teacher')==='1')out.insertAdjacentHTML('beforeend',`<article class="print-chapter">${D.pages['erwartungshorizont.html']}</article>`);}
$$('[data-assessment-widget]').forEach(assessmentUI);bindCompetenceFeedback();drawRadars();bindProgress();setMode(settings.mode,false);$$('[data-student-mode]').forEach(e=>e.addEventListener('change',()=>setMode(e.value)));renderMedia();bindMoodle();bindWork();decorateDocumentPDF();configureWorkbookImport();numberVisibleTasks();formatReadingProse();$$('[data-share-workbook]').forEach(e=>e.addEventListener('click',shareWorkbook));$$('[data-print]').forEach(e=>e.addEventListener('click',()=>window.SOZ_PRINT?window.SOZ_PRINT.print():window.print()));status(assessmentStatus());$$('[data-release-material]').forEach(e=>e.addEventListener('click',()=>{const target=$('[data-delayed-material]');if(target){target.hidden=false;e.hidden=true;}}));window.SOZ_PROGRESS?.mount();status(assessmentStatus());window.SOZ_READY=true;}
window.SOZ_API={availableModes:modes,getState:()=>state,getSettings:()=>settings,setMode,bindProgress,saveSettings,validateState,safeURL,blobDownload,loadScript,renderMedia,mediaHTML,escape,version,key,labels};
start();

function layoutOrientationCompetencies(){if(!['index.html','druckansicht.html'].includes(document.body.dataset.page))return;const root=document.querySelector('.lesson-content .competence-overview,.lesson-content .priority-section');if(!root)return;const chart=root.querySelector('.competence-profile>figure,.weight-radar'),details=root.querySelector('.competence-detail,.orientation-competencies');if(!chart||!details)return;root.querySelectorAll(':scope>p').forEach(p=>p.remove());let layout=root.querySelector('.competence-profile');if(!layout){layout=document.createElement('div');root.append(layout);}layout.classList.add('orientation-competence-layout');layout.append(chart,details);chart.classList.add('orientation-competence-chart');details.classList.add('orientation-competence-list');const fach=[...details.children].find(row=>row.querySelector('strong,h3')?.textContent.trim()==='Fachkompetenz');if(fach){const priority=document.createElement('aside');priority.className='orientation-priority';const title=document.createElement('h3');title.textContent='Vorrangige Kompetenz · Fachkompetenz';priority.append(title);const statement=fach.querySelector('p');if(statement)priority.append(statement);else{const p=document.createElement('p');p.textContent=D.competencies.find(c=>c.label==='Fachkompetenz')?.statement||'';priority.append(p);}root.insertBefore(priority,layout);fach.remove();const heading=root.querySelector(':scope>h2');if(heading)heading.textContent='Kompetenzprofil';const eyebrow=root.querySelector(':scope>.eyebrow');if(eyebrow?.textContent.includes('Vorrangige Kompetenz'))eyebrow.remove();}}
function compactMaterialAccess(){
 document.querySelectorAll('.tools-bar details:has(.material-menu)').forEach(menu=>menu.remove());
 if(document.body.dataset.page==='index.html'){document.querySelectorAll('.lesson-content .material-access,.lesson-content .phase-materials').forEach(section=>section.remove());return;}
 document.querySelectorAll('.lesson-content .material-access,.lesson-content .phase-materials').forEach(section=>{
  if(section.matches('details'))return;
  const heading=section.querySelector('h2');
  const links=section.querySelectorAll('.material-link');
  if(!heading||!links.length)return;
  const details=document.createElement('details');details.className=section.className;details.open=false;
  const summary=document.createElement('summary');summary.textContent=heading.textContent;
  heading.remove();details.append(summary);
  while(section.firstChild)details.append(section.firstChild);
  section.replaceWith(details);
 });
}
compactMaterialAccess();
configureWorkbookImport();
layoutOrientationCompetencies();
const printMaterialStates=new Map();
window.addEventListener('beforeprint',()=>{document.querySelectorAll('details.material-access,details.phase-materials').forEach(d=>{printMaterialStates.set(d,d.open);d.open=true;});});
window.addEventListener('afterprint',()=>{printMaterialStates.forEach((open,d)=>{d.open=open;});printMaterialStates.clear();});

})();

/* Return context travels with local material links, including app WebViews. */
(()=>{
const D=window.SOZPAED;if(!D)return;
const displayNumbers=window.SOZ_PROGRESS_CORE.taskNumbers(D,new DOMParser(),window.SOZ_API?.getSettings().overrides||{});let active=null;
function valid(task){const meta=window.SOZ_PROGRESS_META,tasks=meta?.tasks;if(!tasks)return null;if(!Object.prototype.hasOwnProperty.call(tasks,task)){const migrated=Object.entries(meta.migration?.tasks||{}).find(([id,rule])=>tasks[id]?.signature===rule.signature&&rule.from.some(t=>t.id===task));if(!migrated)return null;task=migrated[0];}const t=tasks[task];if(!['informieren','planen','entscheiden','durchfuehren','bewerten','reflektieren'].includes(t.phase)||t.mode!==1)return null;return {task,page:t.phase+'.html',number:String(displayNumbers[task]||String(task).split(':').pop()),mode:t.mode};}
function read(){if(active)return active;const fromURL=valid(new URLSearchParams(location.search).get('rueckaufgabe'));if(fromURL)return fromURL;try{return valid(JSON.parse(sessionStorage.getItem((window.SOZ_TEACHER_VIEW?.active?'teacher:':'')+'task-focus-return:'+D.id)||'null')?.task);}catch{return null;}}
function decorate(){const saved=read();if(!saved)return;for(const a of document.querySelectorAll('a[href]')){try{const u=new URL(a.getAttribute('href'),location.href);if(u.origin!==location.origin||new URL('.',u).href!==new URL('.',location.href).href||!/^m\d+\.html$/.test(u.pathname.split('/').pop()))continue;u.searchParams.set('rueckaufgabe',saved.task);a.setAttribute('href',u.pathname.split('/').pop()+u.search+u.hash);}catch{}}}
function remember(task){active=valid(task);if(!active)return;try{sessionStorage.setItem((window.SOZ_TEACHER_VIEW?.active?'teacher:':'')+'task-focus-return:'+D.id,JSON.stringify(active));}catch{}decorate();}
window.SOZ_MATERIAL_RETURN={read,remember,decorate};
})();

/* Aufgabenfokus innerhalb der bestehenden Phasenseite. */
((options)=>{'use strict';
const D=window.SOZPAED,P=window.SOZ_PROGRESS;
if(!D||!P||document.body.dataset.teacher||!['informieren.html','planen.html','entscheiden.html','durchfuehren.html','bewerten.html','reflektieren.html'].includes(document.body.dataset.page))return;
const returnTask=new URLSearchParams(location.search).get('aufgabe');const returnMode=window.SOZ_PROGRESS_META?.tasks[returnTask]?.mode;if(returnMode&&Number(document.body.dataset.mode)!==returnMode)window.SOZ_API.setMode(returnMode);
const aiHelpUrl=options.aiHelpByPhase?.[document.body.dataset.page]||options.aiHelpUrl;
const cards=[...document.querySelectorAll('.lesson-content .assignment-frame')];if(!cards.length)return;
// Normalize older editor overrides to the reference's single time/form display.
for(const card of cards){
 const body=card.querySelector('.assignment-body'),meta=body?.querySelector('.assignment-meta[data-task-meta]');if(!meta)continue;
 const time=meta.querySelector('.assignment-time');
 if(time){time.dataset.minutes=card.dataset.taskMinutes||time.dataset.minutes||'';time.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/></svg> ca. '+time.dataset.minutes+' Minuten';body.append(time);}
 meta.remove();
}

let active=null,interval=null,audio=null;const timers=new Map(),records=new Map();
const svg='<svg class="focus-net" viewBox="0 0 100 100" aria-hidden="true"><polygon points="50,8 90,37 75,85 25,85 10,37" fill="#f1f6fa" stroke="#526e83" stroke-width="2.6"/><polygon points="50,23 76,42 66,73 34,73 24,42" fill="none" stroke="#7e96a7" stroke-width="2"/><path d="M50 51L90 37M50 51L75 85M50 51L25 85M50 51L10 37" stroke="#6e879a" stroke-width="2.4"/><path d="M50 51L50 8" stroke="#0078a8" stroke-width="7" stroke-linecap="round"/><circle cx="50" cy="8" r="5" fill="#0078a8"/></svg>';
const clockSvg='<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/></svg>';
function element(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e;}
function button(text,fn){const b=element('button','',text);b.type='button';b.addEventListener('click',fn);return b;}
function separateTaskCommands(body){
 // Format the current, editor-adjusted DOM once for both views. Ranges retain
 // nested emphasis and links; lowercase/inline operators remain in their sentence.
 for(const paragraph of [...body.querySelectorAll('p')]){
  if(paragraph.closest('.assignment-note,.book-reference,.chronology,[data-assessment-widget],table'))continue;
  const starts=[...paragraph.querySelectorAll('strong')].filter(node=>
   (node.matches('.operator:not(.operator-inline)')&&/^[A-ZÄÖÜ]/.test(node.textContent.trim()))||
   /^(Zwischensicherung|Ergebnissicherung):$/.test(node.textContent.trim()));
  for(const start of starts.reverse()){
   const before=document.createRange();before.selectNodeContents(paragraph);before.setEndBefore(start);
   if(!before.toString().trim())continue;
   const tail=document.createRange();tail.selectNodeContents(paragraph);tail.setStartBefore(start);
   const next=paragraph.cloneNode(false);next.removeAttribute('id');next.append(tail.extractContents());paragraph.after(next);
  }
 }
}
function prepareAudio(){try{const K=window.AudioContext||window.webkitAudioContext;if(K){audio||=new K();if(audio.state==='suspended')audio.resume().catch(()=>{});}}catch{}}
function chime(r){if(!r.sound.checked||audio?.state!=='running')return;try{const now=audio.currentTime;[0,.38,.76].forEach(delay=>{[880,1320].forEach((frequency,i)=>{const o=audio.createOscillator(),g=audio.createGain();o.frequency.value=frequency;g.gain.setValueAtTime(0,now+delay);g.gain.linearRampToValueAtTime(i?.055:.11,now+delay+.015);g.gain.exponentialRampToValueAtTime(.001,now+delay+.32);o.connect(g);g.connect(audio.destination);o.start(now+delay);o.stop(now+delay+.34);});});}catch{}}
function timerState(total,key){const base={total,remaining:total,running:false,deadline:0,key};try{const saved=JSON.parse(sessionStorage.getItem(key)||'null');if(saved&&saved.total===total&&Number.isInteger(saved.remaining)&&saved.remaining>=0&&saved.remaining<=total)base.remaining=saved.remaining;}catch{}return base;}
function saveClock(t){try{sessionStorage.setItem(t.key,JSON.stringify({total:t.total,remaining:t.remaining}));}catch{}}
function draw(r){const t=timers.get(r.card);if(!t)return;const ratio=1-t.remaining/t.total,mix=ratio<=.5?ratio*2:(ratio-.5)*2,a=ratio<=.5?[175,202,11]:[17,17,17],b=ratio<=.5?[17,17,17]:[180,35,24];r.time.textContent=String(Math.floor(t.remaining/60)).padStart(2,'0')+':'+String(t.remaining%60).padStart(2,'0');r.time.style.color='rgb('+a.map((v,i)=>Math.round(v+(b[i]-v)*mix)).join(',')+')';r.pause.hidden=t.remaining===0;r.pause.textContent=t.running?'Pause':'Fortsetzen';r.alarm.hidden=t.remaining>0;r.expiryHint.hidden=Boolean(t.remaining||r.checkbox.checked||r.checkbox.disabled||P.readOnly);r.timerNote.textContent=t.remaining?'Die Zeit ist eine Orientierung. Du kannst pausieren und nach Ablauf weiterarbeiten.':'Orientierungszeit erreicht. Du kannst weiterarbeiten.';}
function tick(r){const t=timers.get(r.card);if(!t?.running)return;const previous=t.remaining;t.remaining=Math.max(0,Math.ceil((t.deadline-Date.now())/1000));if(!t.remaining){t.running=false;if(previous>0)chime(r);}if(previous!==t.remaining)saveClock(t);draw(r);}
function pause(r){const t=timers.get(r.card);if(!t)return;tick(r);t.running=false;saveClock(t);draw(r);}
function start(r){const t=timers.get(r.card);if(!t||!t.remaining)return;t.deadline=Date.now()+t.remaining*1000;t.running=true;draw(r);}
function restore(){for(const r of records.values())r.card.append(r.completion);document.querySelectorAll('[data-focus-suppressed]').forEach(e=>{e.classList.remove('focus-suppressed');delete e.dataset.focusSuppressed;});document.body.classList.remove('task-focus');}
function suppress(e){e.dataset.focusSuppressed='';e.classList.add('focus-suppressed');}
function close(focusSummary=true){if(!active)return;const r=active;pause(r);active=null;clearInterval(interval);interval=null;r.details.open=false;restore();if(focusSummary)r.summary.focus();}
document.addEventListener('click',event=>{const link=event.target.closest?.('.task-focus-panel a[href="#kompetenzcheck"]');if(!link||!active)return;const target=document.getElementById('kompetenzcheck');if(!target)return;event.preventDefault();close(false);target.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});});
function open(r){if(active===r)return;window.SOZ_MATERIAL_RETURN?.remember(r.card.dataset.taskId);close(false);active=r;refresh(r);r.details.open=true;r.card.querySelector('.focus-task-footer').insertBefore(r.completion,r.next);document.body.classList.add('task-focus');const content=document.querySelector('.lesson-content');for(const e of content.children){if(!e.contains(r.card)&&!e.matches('.material-access,.phase-materials,.material-actions-row'))suppress(e);}
 for(const c of cards)if(c!==r.card)suppress(c);
 document.querySelectorAll('.brand-header,.main>.navigation,.main>.tools-bar,.phase-mode-title').forEach(suppress);
 const panel=r.card.closest('[data-mode-panel]');if(panel)for(const child of panel.children)if(!child.contains(r.card)&&child!==r.card)suppress(child);
 draw(r);start(r);clearInterval(interval);interval=setInterval(()=>tick(r),200);r.card.querySelector('.task-focus-panel').focus({preventScroll:true});if(!matchMedia('(prefers-reduced-motion: reduce)').matches){const h=r.card.getBoundingClientRect().height;r.card.animate([{height:(r.beforeHeight||h)+'px',overflow:'hidden'},{height:h+'px',overflow:'hidden'}],{duration:350,easing:'ease-out'});r.card.querySelector('.task-focus-panel').animate([{opacity:0,transform:'translateY(12px)'},{opacity:1,transform:'translateY(0)'}],{duration:350,easing:'ease-out'});}const materialBar=document.querySelector('.lesson-content>.material-actions-row,.lesson-content>.material-access,.lesson-content>.phase-materials');if(materialBar)r.card.style.scrollMarginTop=(materialBar.getBoundingClientRect().height+10)+'px';r.card.scrollIntoView({block:'start',behavior:'smooth'});}
function nextRecord(r){const panel=r.card.closest('[data-mode-panel]');const list=cards.filter(c=>c.closest('[data-mode-panel]')===panel);return records.get(list[list.indexOf(r.card)+1]);}
function refresh(r){r.next.disabled=!r.checkbox?.checked||r.checkbox.disabled||P.readOnly;r.summary.classList.toggle('focus-task-done',!!r.checkbox?.checked);r.card.classList.toggle('focus-card-complete',!!r.checkbox?.checked);r.doneMarker.hidden=!r.checkbox?.checked;draw(r);}
for(const card of cards){
 const body=card.querySelector('.assignment-body'),completion=card.querySelector('[data-completion-label]'),checkbox=completion?.querySelector('input');if(!body||!checkbox)continue;
 const number=card.querySelector('.assignment-number')||element('span','assignment-number',card.dataset.taskNumber||'');
 const originalTime=card.querySelector('.assignment-time');const match=originalTime?.textContent.match(/(\d+(?:[.,]\d+)?)\s*Min/i);const taskMinutes=Number(card.dataset.taskMinutes)||(match?Number(match[1].replace(',','.')):0);const seconds=taskMinutes>0?Math.round(taskMinutes*60):0;
 const details=element('details','task-accordion'),summary=element('summary','task-summary');const strip=element('span','focus-symbol-strip'),top=element('span','focus-symbol-top');top.append(number);const logo=card.querySelector('img.assignment-goodnotes');if(logo){const image=logo.cloneNode(true);image.classList.add('focus-goodnotes-logo');top.append(image);}strip.append(top);for(const icon of card.querySelectorAll('.assignment-kind,.assignment-social'))strip.append(icon);const phaseForm=card.closest('[data-mode-panel]')?.querySelectorAll('.phase-meta p')[1];if(phaseForm&&!strip.querySelector('.assignment-social')){const form=element('span','focus-phase-form');const icon=phaseForm.querySelector('svg');if(icon)form.append(icon.cloneNode(true));const formText=phaseForm.querySelector('span')?.textContent.replace(/^Arbeitsform:\s*/,'').trim();if(formText)form.append(element('span','',formText));strip.append(form);}summary.append(strip);
 const preview=element('span','task-preview',(body.querySelector('.assignment-command')||body.querySelector('p')||body).textContent.replace(/\s+/g,' ').trim().slice(0,140));
 const opener=element('span','task-open-label','Bearbeiten');
 const focus=element('div','task-focus-panel');focus.tabIndex=-1;focus.setAttribute('role','region');focus.setAttribute('aria-label','Aufgabenfokus');const competence=element('aside','focus-competence');const copy=element('div','focus-competence-copy');copy.append(element('strong','','Fachkompetenz'),element('p','',D.competencies.find(c=>c.label==='Fachkompetenz')?.statement||''));competence.append(copy);const net=element('span','focus-net-wrap');net.innerHTML=svg;competence.append(net);focus.append(competence);
 const tools=element('div','focus-toolbar'),back=button('Phasenübersicht',()=>close());tools.append(back);const headingRow=element('div','focus-task-heading');headingRow.append(competence,tools);focus.append(headingRow);
 separateTaskCommands(body);
 const originalPreview=body.cloneNode(true);originalPreview.className='task-original-preview';originalPreview.querySelectorAll('.chronology,[data-assessment-widget]').forEach(e=>e.remove());const doneMarker=element('span','task-done-check','✓');doneMarker.setAttribute('aria-label','Aufgabe erledigt');doneMarker.setAttribute('role','img');const r={card,details,summary,checkbox,completion,originalPreview,doneMarker,next:null,sound:null};
 if(seconds){const key=(window.SOZ_TEACHER_VIEW?.active?'teacher:':'')+'task-focus-clock:'+D.id+':'+location.pathname.replace(/[^/]+$/,'')+':'+card.dataset.taskId;timers.set(card,timerState(seconds,key));const timer=element('div','focus-timer'),row=element('div','focus-timer-row'),icon=element('span','focus-clock');icon.innerHTML=clockSvg;const time=element('span','focus-countdown');time.setAttribute('role','timer');time.setAttribute('aria-label','Verbleibende Orientierungszeit');const pauseButton=button('Pause',()=>{prepareAudio();timers.get(card).running?pause(r):start(r);});row.append(icon,time,pauseButton);const note=element('p','focus-timer-note');const soundLabel=element('label','focus-sound'),sound=element('input');sound.type='checkbox';sound.checked=true;sound.addEventListener('change',()=>{if(sound.checked)prepareAudio();});soundLabel.append(sound,document.createTextNode(' 🔔'));soundLabel.title='Signalton ein- oder ausschalten';sound.setAttribute('aria-label','Signalton bei Zeitablauf');const alarm=element('p','focus-alarm');alarm.setAttribute('role','status');const bell=element('span','focus-bell','🔔');bell.setAttribute('aria-hidden','true');alarm.append(bell,document.createTextNode(' Orientierungszeit erreicht'));alarm.hidden=true;
 const expiryHint=element('div','focus-expiry-hint');expiryHint.hidden=true;
 const hint=element('p','','Noch nicht fertig? Sag deiner Lehrkraft Bescheid'+(aiHelpUrl?' oder hol dir Hilfe beim LÖPPT-Piloten.':'.')+' Du kannst weiterarbeiten.');hint.setAttribute('role','status');expiryHint.append(hint);
 if(aiHelpUrl)expiryHint.append(button('LÖPPT-Piloten öffnen',()=>r.helpButton.click()));
 row.append(soundLabel);timer.append(row,note,alarm,expiryHint);tools.append(timer);Object.assign(r,{time,pause:pauseButton,sound,timerNote:note,alarm,expiryHint});draw(r);}
 focus.append(body);
 const help=element('aside','focus-ai-help');
 const helpButton=button('KI-Hilfe öffnen',()=>{
 let dialog=document.querySelector('.ais-help-dialog');
 if(!dialog){dialog=element('dialog','ais-help-dialog');const heading=element('header','ais-help-heading');const title=element('strong','','KI-Hilfe · Löppt-Pilot');title.id='ais-help-title';dialog.setAttribute('aria-labelledby',title.id);heading.append(title,button('Schließen',()=>dialog.close()));const note=element('p','ais-help-note','Hilfe zur Selbsthilfe · Deine Lösung erarbeitest du selbst.');const iframe=element('iframe','ais-help-frame');iframe.title='AIS-Chat – KI-Hilfe zur Selbsthilfe';iframe.src=aiHelpUrl;const info=element('p','ais-help-info','Falls der Chat leer bleibt oder die Anmeldung nicht funktioniert, ist die Einbettung möglicherweise durch AIS oder die Moodle-App eingeschränkt.');dialog.append(heading,note,iframe,info);document.body.append(dialog);}dialog.showModal();
 });const aiLogo=element('span','ais-chat-logo');aiLogo.innerHTML='<svg xmlns="http://www.w3.org/2000/svg" width="142" height="32" viewBox="0 0 142 32" role="img" aria-label="AIS.chat"><title>AIS.chat</title><g fill="none" stroke="#4e248c" stroke-width="3.3" stroke-linecap="round"><rect x="3" y="5" width="20" height="8" rx="4"/><path d="M16 18h7M22 22h2"/></g><text x="33" y="25" fill="#4e248c" font-family="Arial,Helvetica,sans-serif" font-size="23">AIS.chat</text></svg>';r.helpButton=helpButton;helpButton.prepend(aiLogo);helpButton.title='Hilfe zur Selbsthilfe';help.append(helpButton);focus.append(help);
 const solvedText=completion.querySelector('.sr-only');if(solvedText)solvedText.textContent='Aufgabe erledigt';const footer=element('div','focus-task-footer');const next=button('Zur nächsten Aufgabe →',()=>{if(!checkbox.checked||checkbox.disabled||P.readOnly)return;const n=nextRecord(r);if(n)open(n);else close();});next.className='focus-next';r.next=next;const backActions=element('div','focus-back-actions');backActions.append(back);footer.append(backActions,completion,next);focus.append(footer);details.append(summary,focus);card.replaceChildren(details,originalPreview,completion,doneMarker);records.set(card,r);originalPreview.addEventListener('click',event=>{if(!event.target.closest('a,button,input,textarea,select')){if(r.sound?.checked)prepareAudio();r.beforeHeight=card.getBoundingClientRect().height;open(r);}});
 summary.addEventListener('click',event=>{if(details.open){event.preventDefault();return;}r.beforeHeight=card.getBoundingClientRect().height;if(r.sound?.checked)prepareAudio();});details.addEventListener('toggle',()=>{if(details.open)open(r);else if(active===r)close();});checkbox.addEventListener('click',event=>event.stopPropagation());checkbox.addEventListener('change',event=>{event.stopPropagation();refresh(r);});refresh(r);
}
for(const r of records.values())if(!nextRecord(r))r.next.textContent='Zur Phasenübersicht →';
new MutationObserver(()=>close(false)).observe(document.body,{attributes:true,attributeFilter:['data-mode']});
window.addEventListener('pagehide',()=>{if(active)pause(active);clearInterval(interval);});document.addEventListener('keydown',event=>{if(event.key==='Escape'&&active){event.preventDefault();close();}});
window.addEventListener('beforeprint',()=>{close(false);for(const r of records.values())r.details.open=true;document.body.classList.add('focus-print');});window.addEventListener('afterprint',()=>{document.body.classList.remove('focus-print');for(const r of records.values())r.details.open=false;});
const requested=new URLSearchParams(location.search).get('aufgabe');if(requested){const r=[...records.values()].find(r=>r.card.dataset.taskId===requested);if(r)open(r);}
window.SOZ_TASK_FOCUS={close,refresh:()=>records.forEach(refresh)};window.SOZ_SCORM?.subscribe(()=>records.forEach(refresh));
document.body.dataset.taskFocusReady='true';
})(/* LS_TASK_FOCUS_OPTIONS */{"aiHelpUrl":"https://app.ais-chat.schule/ua/characters/2b7bdc3e-19fb-4b9d-baaf-4c17ad2b83d0/dialog?inviteCode=QLDYEBIV"});
/* End shared task focus UI. */
(()=>{
const D=window.SOZPAED;if(!D||!/^m\d+\.html$/.test(document.body.dataset.page||''))return;
document.body.classList.add('material-reading');const main=document.querySelector('.main');
const saved=window.SOZ_MATERIAL_RETURN?.read();if(saved?.mode&&Number(document.body.dataset.mode)!==saved.mode)window.SOZ_API?.setMode(saved.mode);
const bar=document.createElement('div');bar.className='material-topbar';
const nav=document.createElement('details');nav.className='material-switch material-access';
const summary=document.createElement('summary');summary.textContent='Materialzugriff';nav.append(summary);
const choices=document.createElement('nav');choices.setAttribute('aria-label','Andere Materialien');
for(const name of Object.keys(D.pages).filter(n=>/^m\d+\.html$/.test(n))){const original=document.querySelector('.lesson-content .material-link[href="'+name+'"]');const a=original?original.cloneNode(true):document.createElement('a');a.classList.add('material-link');a.href=name;if(!original)a.textContent=D.pageTitles[name]||name.replace('.html','').toUpperCase();if(name===document.body.dataset.page)a.setAttribute('aria-current','page');choices.append(a);}nav.append(choices);bar.append(nav);
const a=document.createElement('a');a.className='button return-task';a.textContent='← Zurück zur Aufgabe';
if(saved){a.href=saved.page+'?aufgabe='+encodeURIComponent(saved.task);}else{a.setAttribute('role','link');a.setAttribute('aria-disabled','true');a.title='Öffne zuerst eine Aufgabe, damit du hier direkt zu ihr zurückkehren kannst.';}
// Outside the clipped shell; follow the visible viewport in mobile WebViews.
document.body.append(a);
const viewport=window.visualViewport;
function positionReturn(){if(!viewport)return;a.style.setProperty('--return-bottom',Math.max(0,document.documentElement.clientHeight-viewport.offsetTop-viewport.height)+'px');a.style.setProperty('--return-right',Math.max(0,document.documentElement.clientWidth-viewport.offsetLeft-viewport.width)+'px');}
positionReturn();viewport?.addEventListener('resize',positionReturn);viewport?.addEventListener('scroll',positionReturn);window.addEventListener('resize',positionReturn);
main?.prepend(bar);
window.SOZ_MATERIAL_RETURN?.decorate();window.SOZ_PROGRESS?.render();
})();

/* Material access to the complete action cycle; retain the same-task shortcut. */
(()=>{
const D=window.SOZPAED;if(!D||!/^m\d+\.html$/.test(document.body.dataset.page||''))return;
const main=document.querySelector('.main');if(!main)return;
const phases=[['index.html','Orientierung'],['handlungssituation.html','Handlungssituation'],['informieren.html','Informieren'],['planen.html','Planen'],['entscheiden.html','Entscheiden'],['durchfuehren.html','Durchführen'],['bewerten.html','Bewerten'],['reflektieren.html','Reflektieren']];
const nav=document.createElement('nav');nav.className='material-phase-navigation';nav.setAttribute('aria-label','Vollständige Handlung');
const heading=document.createElement('strong');heading.textContent='Phasenübersicht';nav.append(heading);
const links=document.createElement('div');links.className='material-phase-links';
function link(index,label){const a=document.createElement('a');a.className='button';a.href=phases[index][0];a.dataset.learningPage=phases[index][0];a.textContent=label||phases[index][1];return a;}
phases.forEach((phase,index)=>links.append(link(index)));nav.append(links);
main.querySelector('.lesson-content')?.after(nav);
window.SOZ_PROGRESS?.render();
})();

/* Only compact material access follows the page; long menus start collapsed. */
(()=>{const menus=[...document.querySelectorAll('.lesson-content>details.material-access,.lesson-content>details.phase-materials')];if(!menus.length)return;const counts=new WeakMap();function measure(){for(const menu of menus){const was=menu.open;menu.open=true;const rows=new Set([...menu.querySelectorAll('a.material-link')].map(a=>Math.round(a.getBoundingClientRect().top)));const long=rows.size>2,previous=counts.get(menu);menu.classList.toggle('material-access-long',long);menu.open=long&&(previous===undefined||previous===false)?false:was;counts.set(menu,long);}}measure();let timer;window.addEventListener('resize',()=>{clearTimeout(timer);timer=setTimeout(measure,100);});document.querySelectorAll('.task-original-preview,.task-summary').forEach(el=>el.addEventListener('click',()=>{for(const menu of menus)if(menu.classList.contains('material-access-long'))menu.open=false;},true));})();
