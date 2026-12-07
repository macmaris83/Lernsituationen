const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),vm=require('node:vm'),cp=require('node:child_process');
const crypto=require('node:crypto');
const root=path.resolve(__dirname,'..');
const parse=source=>JSON.parse(source.slice(source.indexOf('=')+1).trim().replace(/;$/,''));
function canonical(value){return Array.isArray(value)?value.map(canonical):value&&typeof value==='object'?Object.fromEntries(Object.keys(value).sort().map(key=>[key,canonical(value[key])])):value;}
function checkKriegserinnerungenRevision(item,current){
 const name=item.id,folder=path.join(root,item.master);
 const report=JSON.parse(fs.readFileSync(path.join(root,'tools/fixtures/kriegserinnerungen-content-revision-2.1.json'),'utf8'));
 assert.equal(report.schemaVersion,1,name+': explicit content revision schema');
 assert.equal(report.id,name);assert.equal(report.beforeVersion,'2.0');assert.equal(report.afterVersion,'2.1');
 assert.equal(report.beforeCommit,'90f4883480a138fb60f43d9ab6cfa171ad352f93',name+': original release commit');
 // Pin the original release independently of checkout depth; CI may be shallow.
 const before=report.beforeMeta,after=parse(current);
 const digest=crypto.createHash('sha256').update(JSON.stringify(canonical(before))).digest('hex');
 assert.equal(digest,'9f10d1de7404fb0a5de0e584f1f08f4ffd5d821d7e71d218ae64ba1b0891692e',name+': exact original 2.0 metadata');
 assert.deepEqual(report.afterMeta,after,name+': explicitly reviewed 2.1 metadata');
 const data=parse(fs.readFileSync(path.join(folder,'lesson-data.js'),'utf8'));
 const config=parse(fs.readFileSync(path.join(folder,'mode-config.js'),'utf8'));
 const version=JSON.parse(fs.readFileSync(path.join(folder,'Paketversion.json'),'utf8'));
 assert.equal(data.id,name);assert.equal(after.id,name);assert.equal(report.storageVersion,'2026-12-07.1');
 assert.equal(data.version,report.storageVersion,name+': preserve learner storage identity');
 assert.equal(config.packageVersion,'2.1');assert.equal(version.version,'2.1');
 assert.equal(config.packageRevision,name+'-2026-12-07.1-v2.1',name+': isolate obsolete editor overrides');
 const ids=['0:1:1','0:1:2','1:1:1','2:1:1','3:1:1','4:1:1','5:1:1'];
 assert.deepEqual(Object.keys(before.tasks),ids);assert.deepEqual(Object.keys(after.tasks),ids,name+': seven stable task IDs');
 for(const id of ids){assert.equal(after.tasks[id].phase,before.tasks[id].phase);assert.equal(after.tasks[id].mode,1);}
 assert.deepEqual(after.competencies,before.competencies,name+': stable competency identities');
 const changed=ids.filter(id=>before.tasks[id].signature!==after.tasks[id].signature);
 assert.ok(changed.includes('0:1:1'),name+': full film viewing replaces the previous first assignment');
 assert.deepEqual(report.changedTasks,changed,name+': exact declared instruction changes');
 assert.equal(after.migration,null,name+': no credit migration for different content');
 assert.deepEqual(after.legacyOrientationSignatures,[],name+': no obsolete orientation credit');
 assert.notEqual(after.orientationSignature,before.orientationSignature);
 assert.notEqual(after.quizSignature,before.quizSignature);
 const context={console,setTimeout,clearTimeout,location:{pathname:'/revision/index.html'},
  document:{readyState:'loading',addEventListener(){},querySelector(){return null;},querySelectorAll(){return[];},body:{dataset:{},classList:{contains(){return false;}}}},
  addEventListener(){},sessionStorage:{getItem(){return null;},setItem(){}},SOZ_PROGRESS_META:after};
 context.window=context;context.parent=context;vm.createContext(context);
 for(const file of ['assets/progress-core.js','assets/revision185-core.js'])vm.runInContext(fs.readFileSync(path.join(folder,file),'utf8'),context);
 const K=context.SOZ_PROGRESS_CORE,old=K.initial(before,1);old.o=true;
 for(const id of ids)K.setTask(old,before,id,true);
 for(const q of before.quiz){old.q[q.id]=[q.correct,true];old.qf[q.id]=true;}
 const competency=before.competencies[0].id;old.a.assessments[competency]={after:3,evidence:'Vorhandener persönlicher Arbeitsbeleg'};
 assert.equal(K.allComplete(old,before),true,name+': genuine completed 2.0 learner state');
 const resumed=K.sanitize(old,after,1);
 for(const id of ids)assert.equal(resumed.t[id],changed.includes(id)?undefined:before.tasks[id].signature,name+': changed work invalidates, unchanged work survives '+id);
 assert.equal(resumed.o,false,name+': new orientation must be read');
 assert.equal(Object.keys(resumed.q).length,0,name+': obsolete situation answers removed');
 assert.equal(Object.keys(resumed.qf).length,0,name+': obsolete quiz attempt scoring removed');
 assert.equal(K.allComplete(resumed,after),false,name+': old completion cannot finish the new content');
 assert.equal(resumed.a.assessments[competency].evidence,old.a.assessments[competency].evidence,name+': personal evidence is not discarded');
}
const catalog=JSON.parse(fs.readFileSync(path.join(root,'master-katalog.json'))).packages;
const checkedInCatalog=JSON.parse(cp.execFileSync('git',['show','HEAD:master-katalog.json'],{cwd:root,encoding:'utf8'})).packages;
for(const p of catalog.filter(p=>p.typ==='Lernsituation'||['VORLAGE-TRADIERT','VORLAGE-FUENF-LERNWEGE'].includes(p.id))){
 const result=cp.spawnSync(process.execPath,[path.join(__dirname,'test_idn_completion.cjs')],{env:{...process.env,LS_TEST_MASTER:p.master},encoding:'utf8'});
 assert.equal(result.status,0,p.id+'\n'+result.stderr+'\n'+result.stdout);
 const current=fs.readFileSync(path.join(root,p.master,'progress-meta.js'),'utf8');
 if(p.id==='GESCHICHTE-KRIEGSERINNERUNGEN'&&p.version==='2.1'){
  checkKriegserinnerungenRevision(p,current);
  console.log('PASS',p.id,'100 XP, explicit pinned 2.0→2.1 content revision, stable identities, changed progress invalidated');
  continue;
 }
 if(!checkedInCatalog.some(item=>item.id===p.id)){
  // A genuinely new catalog entry has no previous learner state in HEAD.
  // Require its explicit initial snapshot; existing IDs retain every check below.
  const initial=JSON.parse(fs.readFileSync(path.join(root,'tools/fixtures/traditional-path-baseline.json'),'utf8'))[p.id];
  const after=JSON.parse(current.slice(current.indexOf('=')+1).trim().replace(/;$/,''));
  assert.ok(initial,p.id+': new package requires an explicit initial preservation baseline');
  assert.equal(initial.id,p.id,p.id+': new package needs its own stable content identity');
  for(const field of ['id','tasks','quiz','quizSignature','orientationSignature','flashcard','orientationVideo']){
   // capture() records missing optional activities as null through Python dict.get().
   const value=['flashcard','orientationVideo'].includes(field)?after[field]??null:after[field];
   assert.deepEqual(value,initial[field],p.id+': match initial '+field);
  }
  assert.ok(Object.values(after.tasks).every(task=>task.mode===1),p.id+': new package uses only the traditional path');
  console.log('PASS',p.id,'100 XP, completion, failures, retry, reopen, explicit initial preservation baseline');
  continue;
 }
 const baseline=cp.execFileSync('git',['show','HEAD:'+p.master+'/progress-meta.js'],{cwd:root,encoding:'utf8'});
 if(p.id==='VORLAGE-FUENF-LERNWEGE'){
  assert.equal(current,baseline,p.id+': five-path template remains unchanged');
 }else{
  const parse=source=>JSON.parse(source.slice(source.indexOf('=')+1).trim().replace(/;$/,''));
  const before=parse(baseline),after=parse(current);
  const w1=Object.fromEntries(Object.entries(before.tasks).filter(([,task])=>task.mode===1));
  if(JSON.stringify(after.tasks)!==JSON.stringify(w1)){
   const report=JSON.parse(fs.readFileSync(path.join(root,'tools/fixtures/task-slimming-report.json'),'utf8'));
   const change=report.packages.find(item=>item.id===p.id);
   assert.ok(change,p.id+': changed task groups require an explicit migration report');
   assert.deepEqual(change.beforeMeta.tasks,before.tasks,p.id+': grouping starts at the checked-in task metadata');
   assert.deepEqual(change.afterMeta.tasks,after.tasks,p.id+': grouping produces exactly the reported task metadata');
   assert.deepEqual(change.afterMeta.migration,after.migration,p.id+': retain the reported AND migration rules');
  }
  for(const field of Object.keys(before).filter(key=>!['tasks','migration','resumePages','legacyTaskDictionaries'].includes(key))){
   if(field==='orientationSignature'&&after[field]!==before[field]){
    assert.equal(p.id,'BRC-LG01-LS05','only the requested orientation title changes its signature');
    assert.equal(after[field],'0b943fa7',p.id+': framed-title signature');
    assert.equal(after.migration.orientationSignature,after[field],p.id+': guarded orientation migration');
    assert.ok(after.migration.orientationSignatures.includes(before[field]),p.id+': previous orientation stays read');
   }else assert.deepEqual(after[field],before[field],p.id+': preserve '+field);
  }
  for(const [id,rule] of Object.entries(after.migration?.tasks||{})){
   assert.ok(after.tasks[id]?.mode===1,p.id+': no obsolete task migration');
   assert.equal(rule.signature,after.tasks[id].signature,p.id+': migration targets the current group signature');
   assert.ok(rule.from.length>0&&rule.from.every(old=>/^\d+:1:\d+$/.test(old.id)),p.id+': preserve W1-only constituent requirements');
  }

 }
 console.log('PASS',p.id,'100 XP, completion, failures, retry, reopen, explicit task migration, preserved content metadata');
}
