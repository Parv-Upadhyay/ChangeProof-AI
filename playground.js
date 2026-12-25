const el=id=>document.getElementById(id);
const keys=['baseline','candidate'];
const pretty=value=>JSON.stringify(value,null,2);
let report,revision=0;
function reset(message=''){
 revision++;
 report=null;
 el('export').hidden=true;
 el('output').replaceChildren();
 el('status').textContent=message;
}
function add(parent,tag,text){
 const child=document.createElement(tag);
 child.textContent=text;
 parent.append(child);
 return child;
}
for(const key of keys){
 const card=add(el('editors'),'article','');
 const row=add(card,'div','');
 row.className='row';
 const title=key==='baseline'?'Baseline':'Candidate';
 add(row,'h2',title);
 const picker=add(add(row,'label','Open JSON'),'input','');
 picker.type='file';
 picker.accept='.json,application/json';
 picker.setAttribute('aria-label','Open '+key+' file');
 const input=add(card,'textarea','');
 input.id=key;
 input.setAttribute('aria-label',title+' JSON');
 input.spellcheck=false;
 input.oninput=()=>reset();
 picker.onchange=async()=>{
   const file=picker.files[0];
   if(!file)return;
   picker.value='';
   input.value='';
   reset();
   if(file.size>2097152)return reset('File exceeds 2 MiB.');
   try{input.value=await file.text();reset()}catch{reset('Could not read the file.')}
 };
}
function sample(){
 const schema={type:'object',required:['id'],properties:{id:{type:'string'}}};
 const op={responses:{200:{description:'Order',content:{'application/json':{schema}}}}};
 const data={openapi:'3.0.3',info:{title:'Orders',version:'1.0'},paths:{'/order':{get:op}}};
 el('baseline').value=pretty(data);
 switch(el('sample').value){
 case 'rename':schema.required=['order_id'];schema.properties={order_id:{type:'string'}};break;
 case 'type':schema.properties.id.type='integer';break;
 case 'query':op.parameters=[{name:'region',in:'query',required:true,schema:{type:'string'}}];break;
 case 'remove':data.paths={};break;
 case 'safe':schema.properties.note={type:'string'};
 }
 el('candidate').value=pretty(data);
 reset();
}
el('example').onclick=sample;
el('clear').onclick=()=>{keys.forEach(k=>el(k).value='');reset()};
el('copy').onclick=()=>{el('candidate').value=el('baseline').value;reset()};
function display(data){
 report=data;
 el('export').hidden=false;
 const out=el('output');
 const n=data.findings.length;
 el('status').textContent=n?n+' potential incompatibilit'+(n===1?'y':'ies'):'No risks detected by supported rules';
 add(out,'p','Operations: '+data.baseline_operations+' → '+data.candidate_operations+' · Added: '+data.added_operations);
 for(const warning of data.warnings)add(out,'p',warning);
 for(const f of data.findings){
   const card=add(out,'article','');
   add(card,'h2',f.rule.replaceAll('_',' '));
   add(card,'code',f.location);
   const grid=add(card,'div','');
   grid.className='grid';
   for(const k of ['old','new']){
     const item=add(grid,'div','');
     add(item,'b',k==='old'?'Baseline':'Candidate');
     add(item,'pre',f[k]===null?'Absent':pretty(f[k]));
   }
 }
}
el('compare').onclick=async()=>{
 reset('Comparing…');
 const id=revision;
 const parts=[];
 for(const k of keys){
   const text=el(k).value.trim();
   try{JSON.parse(text)}catch{return reset('Invalid JSON in '+k+'. Check quotes, braces and commas.')}
   parts.push(JSON.stringify(k)+':'+text);
 }
 const body='{'+parts.join(',')+'}';
 if(new Blob([body]).size>2097152)return reset('Combined JSON exceeds 2 MiB.');
 el('compare').disabled=true;
 try{
   const response=await fetch('/compare',{method:'POST',headers:{'Content-Type':'application/json','X-ChangeProof':'demo'},body});
   const data=await response.json();
   if(id!==revision)return;
   if(response.ok)display(data);else reset(data.error);
 }catch{if(id===revision)reset('Comparison unavailable. Check the local server.')}
 finally{el('compare').disabled=false}
};
el('export').onclick=()=>{
 if(!report)return;
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob([pretty(report)],{type:'application/json'}));
 link.download='contract-findings.json';
 link.click();
 setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
sample();
