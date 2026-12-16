/* Optionales Lernvideo für Informieren, keine Lernstandserfassung. */
(()=>{"use strict";
const source=document.currentScript;
const title=source.dataset.title||"Lernvideo";
const duration=source.dataset.duration||"";
const selector=".brc-lernvideo";
function ensureVideo(){
 if(document.body.dataset.page!=="informieren.html")return;
 const content=document.querySelector(".lesson-content");
 if(!content||content.querySelector(selector))return;
 const material=content.querySelector(".phase-materials,.material-access,.material-actions-row");
 const template=document.querySelector("#brc-lernvideo-template");
 if(!template)return;
 const copy=template.content.cloneNode(true);
 if(material)material.after(copy);
 else {const hero=content.querySelector(".hero");if(hero)hero.after(copy);else content.prepend(copy);}
}
function pause(card){card.querySelector("video")?.pause();}
function initialize(){
 ensureVideo();
 document.addEventListener("toggle",e=>{if(e.target.matches?.(selector)&&!e.target.open)pause(e.target);},true);
 document.addEventListener("visibilitychange",()=>{if(document.hidden)document.querySelectorAll(selector).forEach(pause);});
 document.addEventListener("pagehide",()=>document.querySelectorAll(selector).forEach(pause));
 new MutationObserver(()=>{document.querySelectorAll(selector).forEach(card=>{if(card.hidden||card.classList.contains("focus-suppressed")||document.body.classList.contains("task-focus")){pause(card);}});})
 .observe(document.body,{subtree:true,attributes:true,attributeFilter:["class","hidden","data-focus-suppressed"]});
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",initialize,{once:true});else initialize();
})();
