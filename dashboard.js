const scenarios={
 rename:['Users API field rename','Response returned customer_id instead of user_id.','user_id: string','customer_id: string','Keep user_id on the original route and expose customer_id under /v2/users/{uid}.'],
 moved_route:['Users endpoint moved','HTTP 404 on the original Users route.','GET /users/{uid}','GET /members/{uid}','Restore the original endpoint as an alias and keep the new route.'],
 required_query:['Required region parameter','HTTP 422 when region is omitted.','GET /users/{uid}','GET /users/{uid}?region=us','Make region optional so existing clients can omit it.'],
 changed_value:['Unexpected response value','The user name changed despite an identical schema.','name: "Demo User"','name: "Unknown"','Manual investigation required.']
};
const info=r=>scenarios[r.scenario||'rename'];
let metrics;
function benchmarks(){
 if(!metrics)return '<article>Saved benchmark data unavailable.</article>';
 const {before:b,after:a}=metrics;
 const chart=(title,n,d)=>`<div class="row"><b>${title}</b><code>${n} / ${d}</code></div><div class="bar" style="background:#eceaf6"><i style="flex:none;width:${100*n/d}%;background:#6952d6"></i></div>`;
 const correct=x=>x.true_positive+Math.round((1-x.false_positive_rate)*(x.cases-x.breaking));
 return `<div class="grid"><article><h2>Contract classification</h2><p class="muted space">Saved development results · ${a.breaking} breaking changes</p><div class="space">${chart('Original comparator',correct(b),b.cases)}${chart('Revised comparator',correct(a),a.cases)}</div><p>We adjusted the comparator using these cases. This measures regression coverage.</p></article>
 <article><h2>Repair strategy selection</h2><p class="muted space">Hand-written diagnostic messages</p><div class="space">${chart('Original classifier',b.model_correct,b.model_calls)}${chart('With context filter',a.model_correct,a.model_calls)}</div><p>Vague wording still causes errors. The same probes informed the filter.</p></article></div>
 <article class="space"><h2>Try the failure the schema misses</h2><p class="space">Choose New analysis · Unexpected response value. The response still contains a string, but the trusted test checks the actual name. The release stays blocked.</p><p class="muted space">Charts use saved benchmark files, separate from the current run. Only the Users rename in the 32 cases ran through service verification. Two additional repair demos use controlled service changes.</p></article>`
}
const $=s=>document.querySelector(s), esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const tabs=['Overview','Test evidence','Patch review','Benchmarks','History'];
let records=[], current, tab=0, node='users';
const tag=(s,c='')=>`<span class="tag ${c}">${esc(s)}</span>`;
const action=(s,t)=>`<button class="link" data-tab="${t}">${s} →</button>`;
const stamp=x=>new Date(x.date).toLocaleString();
function persist(){
 try{localStorage.setItem('changeproof.v1',JSON.stringify(records))}
 catch{$('#notice').textContent='Browser storage unavailable. History is temporary.'}
}
function accept(x){
 current=records.find(y=>y.date===x.date);
 if(!current){current=x;records.unshift(x);records.length=Math.min(records.length,15);persist()}
 tab=0;node='users';render()
}
function download(data,name){
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data],{type:'text/plain'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function counts(r){
 return Object.entries(r.runs).map(([k,v])=>{
 const logs=Object.values(v.checks||{});
 return `<div class="row"><strong style="text-transform:capitalize">${esc(k)}</strong>${logs.length?tag(v.passed+'/'+logs.length+' passed',v.failed?'bad':'ok'):tag('Incomplete','bad')}</div>
 <div class="bar">${logs.map(l=>'<i class="'+(l===null?'':'fail')+'"></i>').join('')}</div>`
 }).join('')
}
function graph(r){
 const d=r.analysis.declared_dependencies;
 const nodes=[d.provider,...d.direct];
 const logs=Object.entries(r.runs.candidate?.checks||{}).filter(([k])=>node==='users'?k==='test_users_contract':k.includes('/'+node));
 const failed=logs.find(([,v])=>v!==null);
 return `<article><div class="row"><h2>Dependency map</h2>${tag('Manifest')}</div>
 <div class="graph"><svg viewBox="0 0 400 200" preserveAspectRatio="none" aria-hidden="true">
 <path d="M156 50 H185 Q200 50 200 65 V135 Q200 150 185 150 H156 M200 100 H239" stroke="#9686de" stroke-width="2" fill="none"/><path d="M232 94L243 100L232 106Z" fill="#7056cf"/></svg>
 ${nodes.map((n,i)=>`<button data-node="${esc(n)}" class="${node===n?'chosen':''}" style="left:${i?4:61}%;top:${i?i===1?25:75:50}%;transform:translateY(-50%);text-transform:capitalize">${esc(n)}<small>${i?'Direct consumer':'Changed provider'}</small></button>`).join('')}</div>
 <div class="row"><b style="text-transform:capitalize">${esc(node)}</b>${failed?tag('Candidate failed','bad'):logs.length?tag('Passed','ok'):tag('Untested')}</div>
 <p class="muted space">${failed?node==='users'?info(r)[1]:failed[1].includes('502')?'HTTP 502 · Users lookup failed':'See failure log.':'Select a service to inspect its candidate checks.'}</p>
 <small>Consumer → provider · Only declared connections are shown.</small></article>`
}
function overview(r){
 const f=r.analysis?.potential_incompatibilities?.[0];
 return `<div class="grid">${r.analysis?graph(r):'<article>Dependency data unavailable</article>'}
 <article><div class="row"><h2>Test outcomes</h2>${action('View logs',1)}</div><div class="space">${counts(r)||'No tests recorded.'}</div>
 <p class="muted">${r.runs.repaired?'Repair includes three extra compatibility checks.':'No repair run recorded.'}</p></article>
 <article><div class="row"><h2>Contract change</h2>${tag('Candidate')}</div>
 ${r.runs.candidate?`<p class="mono line">${esc(f?.location||'GET /users/{uid}')}</p><p class="space">${esc(f?.rule.replaceAll('_',' ')||'Controlled fixture change')}</p><pre><span class="del">− ${info(r)[2]}</span><span class="add">+ ${info(r)[3]}</span></pre><small>demo/services.py · Users</small>`:'No candidate run.'}</article>
 <article><div class="row"><h2>AI diagnosis</h2>${tag('Local classifier')}</div>
 ${r.model?`<p class="line mono">${esc(r.model.input)}</p><p class="space"><code>${esc(r.model.strategy)}</code></p><p class="space">${r.proposal?info(r)[4]:'Manual review required.'}</p><small>Strategy selected by the model · Fixed repair template</small>`:'No prediction recorded.'}</article></div>`
}
function tests(r){
 return Object.entries(r.runs).map(([name,v])=>`<article><div class="row"><h2 style="text-transform:capitalize">${esc(name)}</h2>${tag(v.error||v.passed+' passed · '+v.failed+' failed',v.error||v.failed?'bad':'ok')}</div>
 ${Object.entries(v.checks||{}).map(([k,log])=>`<details class="line" ${log?'open':''}><summary>${log?tag('Fail','bad'):tag('Pass','ok')} <span class="mono">${esc(k)}</span></summary><pre>${esc(log||'Passed without a recorded failure.')}</pre></details>`).join('')}</article>`).join('')||'No tests recorded.'
}
function patch(r){
 if(!r.patch)return '<article>No patch was proposed.</article>';
 return `<article><div class="row"><h2>${esc(r.proposal.path)}</h2><button id="diff">↓ Download patch</button></div>
 <p class="space">${info(r)[4]}</p>
 <p class="muted">Fixed template · One allowed file · Original tests unchanged · ${r.scenario?"Generated fixture":"Proposed against cf6a606"}</p>
 <pre>${r.patch.split('\n').map(l=>'<span class="'+(l.startsWith('+')?'add':l.startsWith('-')?'del':l.startsWith('@@')?'hunk':'')+'">'+esc(l)+'</span>').join('')}</pre>
 <div class="row"><label for="review">Local review · No merge or deployment</label><select id="review">${['Pending review','Approved','Changes requested'].map(x=>'<option '+(current.review===x?'selected':'')+'>'+x+'</option>').join('')}</select></div></article>`
}
function historyView(){
 return '<article><h2>Recent runs in this browser</h2>'+records.map((x,i)=>`<div class="row line"><button data-index="${i}">${info(x.report)[0]} · ${stamp(x)}</button>${esc(x.report.decision)} ${tag(x.review||'Pending review')}</div>`).join('')+'</article>'
}
function render(){
 $('#download').disabled=!current;
 if(!current){$('#app').innerHTML='<article><h2>Start a new analysis</h2><p>Choose a reviewed scenario to generate local evidence.</p></article>';return}
 const r=current.report,ok=r.decision==='Repaired, ready for review'&&r.runs.repaired?.passed===8;
 $('#app').innerHTML=`<div class="row"><div><div class="eyebrow">E-commerce API / Release review</div><h1>${info(r)[0]}</h1></div>${tag(current.review||'Pending review')}</div>
 <div class="actions muted"><code>4c9d9e2 → ${r.scenario?"generated fixture":"cf6a606"}</code> ${stamp(current)} · ${current.seconds?current.seconds+' s total':'Duration unavailable'} · ${esc(r.mode)}</div>
 <nav>${tabs.map((t,i)=>`<button class="${i===tab?'active':''}" data-tab="${i}">${t}</button>`).join('')}</nav>
 <article class="banner row"><div><div class="eyebrow">Release decision</div><h2>${esc(r.decision)}</h2><p class="muted">${esc(r.error||r.reason||(ok?'The candidate remains blocked. The proposed fix passed all eight checks.':'Review the recorded checks before proceeding.'))}</p></div>
 ${tab!==2&&r.patch?'<button data-tab="2">Review patch →</button>':''}</article>${[overview,tests,patch,benchmarks,historyView][tab](r)}`;
}
$('#app').onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.id==='diff')return download(current.report.patch,'users.patch');
 if(b.dataset.tab!=null)tab=Number(b.dataset.tab);
 if(b.dataset.node)node=b.dataset.node;
 if(b.dataset.index!=null){current=records[Number(b.dataset.index)];tab=0}
 render()
};
$('#app').onchange=e=>{if(e.target.id==='review'){current.review=e.target.value;persist();render()}};
$('#download').onclick=()=>download(JSON.stringify(current,null,2),'changeproof-report.json');
$('#new').onclick=()=>$('dialog').showModal();
$('#cancel').onclick=()=>$('dialog').close();
async function load(run){
 $('#new').disabled=true;
 $('#notice').textContent=run?'Running local verification. Previous evidence remains visible.':'Loading evidence…';
 try{
 const response=await fetch(run?'/run':'/latest',run?{method:'POST',headers:{'X-ChangeProof':'demo','X-Scenario':$('#scenario').value}}:{});
 const x=await response.json();if(!response.ok)throw Error(x.error);
 $('#notice').textContent='';
 if(x && (run||!current||x.date>current.date))accept(x);else render()
 }catch(e){$('#notice').textContent=e.message;render()}finally{$('#new').disabled=false}
}
$('#run').onclick=()=>{$('dialog').close();load(true)};
try{records=JSON.parse(localStorage.getItem('changeproof.v1')||'[]');current=records[0]}catch{}
fetch('/metrics').then(r=>r.json()).then(x=>{metrics=x;if(tab===3)render()}).catch(()=>{});
load(false);
