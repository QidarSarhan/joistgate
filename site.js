'use strict';
const get=id=>document.getElementById(id);
const ar=document.documentElement.lang==='ar', t=(en,arabic)=>ar?arabic:en;
const sentence=get('sentence'),field=get('field'),reduce=matchMedia('(prefers-reduced-motion: reduce)');
const sample=t('Search p95 < 200ms, p99 < 500ms.','البحث ⁦p95<200ms⁩، ⁦p99<500ms⁩.');
let previous='',visible=true;
new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;if(!visible)stop()}).observe(field);
function stop(){field.getAnimations({subtree:true}).forEach(a=>a.cancel())}
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
reduce.addEventListener('change',stop);
function finding(id,name,bad,msg){
 const row=get(id),code=document.createElement('bdi'),description=document.createElement('span');
 row.classList.toggle('pass',!bad);
 code.dir='ltr';code.textContent=name;description.textContent=msg;
 row.replaceChildren(code,description);
}
function render(){
 const {missing,vague}=checkLine(sentence.value);
 const bad=[];if(vague)bad.push(9);if(missing.length)bad.push(3);
 const count=49-bad.length;
 const targets=missing.map(x=>'p'+x).join(t(' and ',' و'));
 finding('vague','G1-09',!!vague,vague?t('“'+vague+'” has no measurable target.','«'+vague+'» بلا هدف قابل للقياس.'):t('No vague wording flagged.','لا توجد كلمة مبهمة بلا مقياس.'));
 finding('latency','G1-03',missing.length,missing.length?t('Missing '+targets+' latency '+(missing.length===2?'targets.':'target.'),'حدّد زمن الاستجابة لـ'+targets+'.'):t('Both latency targets found.','تم تحديد زمن الاستجابة لكلا المئينين.'));
 get('total').firstChild.data=String(count);
 document.querySelector('.key').classList.toggle('good',!bad.length);
 get('try').textContent=sentence.value===sample?t('Try “fast”','جرّب «سريع»'):t('Try a target','جرّب هدفًا');
 field.setAttribute('aria-label',t(count+' of 49 checks passed. Two checks run live.', 'نجح '+count+' من 49 فحصًا. فحصان مباشران.'));
 const state=JSON.stringify(bad);
 if(previous===state)return;
 stop();
 field.innerHTML=fieldArt(bad);
 const gates=t(['Requirements','Domain model','Decisions and diagrams','Data and backlog'],['المتطلبات','نموذج النطاق','القرارات والمخططات','البيانات والمهام']);
 for(const cell of field.querySelectorAll('[data-check]')){
   const id=cell.dataset.check;
   const title=document.createElementNS('http://www.w3.org/2000/svg','title');
   const check=id==='G1-09'?t('Vague wording','غموض الصياغة'):id==='G1-03'?t('Latency targets','زمن الاستجابة'):'';
   const result=check?(bad.includes(Number(id.slice(-2)))?t('Live · Failed','مباشر · فشل'):t('Live · Passed','مباشر · نجح')):t('BookNook · Recorded pass','BookNook · نجاح مسجّل');
   title.textContent=[id,check||gates[Number(id[1])-1],result].join(' · ');
   cell.prepend(title);
 }
 if(previous&&visible&&!document.hidden&&!reduce.matches){
  const before=JSON.parse(previous);
  for(const cell of field.querySelectorAll('[data-check]')){
   const id=cell.dataset.check,k=id==='G1-03'?3:id==='G1-09'?9:0;
   const change=Number(bad.includes(k))-Number(before.includes(k));
   const distance=change?62*change:-Math.max(2,13-Math.abs(cell.transform.baseVal[0].matrix.e-205)/47);
   const delay=change?0:Math.abs(cell.transform.baseVal[0].matrix.e-205)*.45;
   cell.animate([{transform:'translateY('+distance+'px)'},{transform:'translateY('+(-distance*.16)+'px)',offset:.7},{transform:'translateY(0)'}],{duration:490,delay,easing:'ease-out',composite:'add'});
  }
 }
 previous=state;
}
sentence.addEventListener('input',()=>{sentence.value=sentence.value.replace(/[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]+/gu,' ');render()});
sentence.addEventListener('keydown',e=>{if(e.key==='Enter')e.preventDefault()});
function change(value){sentence.value=value;render();sentence.scrollTop=0}
get('try').onclick=()=>change(sentence.value===sample?sentence.defaultValue:sample);
get('reset').onclick=()=>change(sentence.defaultValue);
render();
const menu=document.querySelector('.menu');
function closeMenu(){get('nav').classList.remove('open');menu.setAttribute('aria-expanded','false')}
menu.onclick=()=>menu.setAttribute('aria-expanded',String(get('nav').classList.toggle('open')));
get('nav').onclick=closeMenu;
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&get('nav').classList.contains('open')){closeMenu();menu.focus()}});
document.addEventListener('click',e=>{if(!e.target.closest('header'))closeMenu()});
function activate(tab){
 document.querySelectorAll('.tabs button').forEach(b=>{
   b.setAttribute('aria-pressed',String(tab===b));get(b.getAttribute('aria-controls')).hidden=tab!==b;
 });
}
document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>activate(b));
function anchor(){const el=get(location.hash.slice(1));if(el?.matches('.pane,.tabs button')){activate(el.matches('.pane')?get(el.getAttribute('aria-labelledby')):el);el.scrollIntoView()}}
window.addEventListener('hashchange',anchor);anchor();
document.querySelectorAll('.copy').forEach(button=>{
 const original=button.innerHTML;
 button.onclick=async()=>{
  const code=button.previousElementSibling;
  let success=true;
  try{await navigator.clipboard.writeText(code.textContent)}catch{
    const sel=getSelection();sel.selectAllChildren(code);success=document.execCommand('copy');if(success)sel.removeAllRanges();
  }
  button.textContent=success?'✓':t('Select','حدّد');
  button.setAttribute('aria-label',success?t('Copied','تم النسخ'):t('Select text','حدّد النص'));
  clearTimeout(button.timer);button.timer=setTimeout(()=>{button.innerHTML=original;button.setAttribute('aria-label',t('Copy','نسخ'))},1700);
 };
});
