import {icon} from './icons.js';
import * as overview from './overview.js';
import * as activity from './activity.js';
import * as leads from './leads.js';
import * as calendar from './calendar.js';
import * as fees from './fees.js';
import * as settings from './settings.js';
const $=s=>document.querySelector(s);
const labels={overview:['Overview','Good afternoon, Preet','Track your leads, follow-ups, and verified fees in one place.'],activity:['Activity','Activity','Every fee, expense, and adjustment in one place.'],leads:['Leads','Leads','Move through the sample pipeline and see where each enquiry stands.'],calendar:['Schedule','Schedule','See sample follow-ups and enrollment dates at a glance.'],fees:['Fees','Fees','Review sample receipts and see what’s still due.'],ads:['Ads','Ads','See how sample Meta spend connects to enquiries and enrollments.'],settings:['Settings','Settings','Make this dashboard work the way you do.']};
const modules={overview,activity,leads,calendar,fees,settings};
const palettes={lagoon:['#169e82','#ef6554','#e9b842','#9056ed'],spectrum:['#6639ea','#eb3b83','#a5ef45','#f2a12d'],citrus:['#e84c2d','#e9ab22','#29b56c','#7541e8'],berry:['#bf236b','#793be8','#ed895c','#3ac58b']};
let state={theme:'light',palette:'lagoon',reduced:false};
try{const saved=JSON.parse(localStorage.getItem('ditr-dashboard-appearance-v1')); if(saved){if(['light','dark'].includes(saved.theme))state.theme=saved.theme;if(Object.hasOwn(palettes,saved.palette))state.palette=saved.palette;state.reduced=saved.reduced===true;}}catch{}
let route='overview';
const dialog=$('#panel');
const main=$('#main');
function store(){try{localStorage.setItem('ditr-dashboard-appearance-v1',JSON.stringify(state));}catch{}}
function theme(){
 document.documentElement.dataset.theme=state.theme;
 document.documentElement.dataset.palette=state.palette;
 document.documentElement.dataset.motion=state.reduced?'off':'on';
 palettes[state.palette].forEach((c,i)=>document.documentElement.style.setProperty(i?'--color-'+(i+1):'--accent',c));
 document.querySelectorAll('[data-theme-button]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.themeButton===state.theme)));
}
function animate(work,event){
 if(!document.startViewTransition||state.reduced||matchMedia('(prefers-reduced-motion: reduce)').matches||dialog.open){work();return;}
 const bx=event?.clientX,by=event?.clientY;
 const x=bx>0?bx:innerWidth*.65,y=by>0?by:innerHeight*.3;
 const radius=Math.hypot(Math.max(x,innerWidth-x),Math.max(y,innerHeight-y));
 const transition=document.startViewTransition(work);
 transition.ready.then(()=>document.documentElement.animate(
   {clipPath:[`circle(0px at ${x}px ${y}px)`,`circle(${radius}px at ${x}px ${y}px)`]},
   {duration:350,easing:'cubic-bezier(.24,.61,.45,1)',pseudoElement:'::view-transition-new(root)'}
 )).catch(()=>{});
}
function setAppearance(changes, redraw=true,event){
 const update=()=>{Object.assign(state,changes);theme();store();if(redraw&&route==='settings')render(false,false);};
 if(Object.hasOwn(changes,'reduced')) update(); else animate(update,event);
}
const settingsAPI=()=>({...state,setTheme:(theme,event)=>setAppearance({theme},true,event),setPalette:(palette,event)=>Object.hasOwn(palettes,palette)&&setAppearance({palette},true,event),setReduced:reduced=>setAppearance({reduced}),replay:()=>{dialog.close(); if(route==='overview')render(true,false);else location.hash='overview';}});
function ads(){
 return '<div class="ads-grid">'+[['Spend this month','₹3,820','of ₹6,000 sample baseline'],['Enquiries','24','from sample Meta campaigns'],['Verified enrollment fees','₹48,000','from 8 sample enrollments']].map(([x,y,z])=>'<div class="shell-card"><span>'+x+'</span><strong>'+y+'</strong><small>'+z+'</small></div>').join('')+'</div><section class="shell-card ads-table"><h2>Campaign overview</h2><p>Sample reporting only. No Meta account connected.</p><div class="table-scroll"><table><thead><tr><th>Campaign</th><th>Spend</th><th>Leads</th><th>Enrolled</th></tr></thead><tbody><tr><td>Course enquiries</td><td>₹2,540</td><td>16</td><td>5</td></tr><tr><td>December admissions</td><td>₹1,280</td><td>8</td><td>3</td></tr></tbody></table></div></section>';
}
function render(entrance=true,focus=true){
 const next=location.hash.slice(1);
 route=Object.hasOwn(labels,next)?next:'overview';
 const [tab,title,subtitle]=labels[route];
 document.title=tab+' · DITR Prototype';
 $('#title').textContent=title;$('#subtitle').textContent=subtitle;
 document.querySelectorAll('nav a').forEach(a=>a.getAttribute('href')==='#'+route?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
 const view=$('#view'),section=modules[route];
 view.innerHTML=route==='ads'?ads():section[route]();
 if(route==='overview')section.mountOverview?.(view);
 else if(route==='settings')section.bindSettings?.(view,settingsAPI());
 else section['bind'+route[0].toUpperCase()+route.slice(1)]?.(view);
 if(entrance&&!state.reduced&&!matchMedia('(prefers-reduced-motion: reduce)').matches){main.classList.remove('enter');void main.offsetWidth;main.classList.add('enter');}
 if(focus){window.scrollTo(0,0);main.focus({preventScroll:true});}
}
$('.sections').innerHTML=Object.keys(labels).map(k=>'<a href="#'+k+'" aria-label="'+labels[k][0]+'" title="'+labels[k][0]+'">'+icon(k)+'</a>').join('');
document.querySelectorAll('.theme button').forEach(b=>{b.innerHTML=icon(b.dataset.themeButton);b.onclick=event=>setAppearance({theme:b.dataset.themeButton},true,event);});
const titles={search:'Search dashboard',updates:'Prototype updates',help:'About this prototype',account:'Your workspace',palette:'Color palette'};
for(const b of document.querySelectorAll('.utility button'))b.innerHTML=icon(b.dataset.open);
const navLinks=()=>Object.keys(labels).map(k=>'<a data-page="'+k+'" href="#'+k+'">'+icon(k)+' '+labels[k][0]+'</a>').join('');
function open(kind){
 if(dialog.open)return;
 $('#modal-title').textContent=titles[kind];
 const body=$('#modal-body');
 body.innerHTML={
 search:'<label class="sr" for="search-pages">Filter pages</label><input id="search-pages" placeholder="Search pages…" autocomplete="off"><nav aria-label="Search results" class="modal-nav">'+navLinks()+'</nav><p id="no-results" hidden>No matching pages.</p>',
 updates:'<p><strong>Dashboard preview</strong></p><p>All information shown here is fictional. There are no live integrations.</p>',
 help:'<p>Explore the dashboard, sample leads, receipts, schedule, and display settings. Nothing is sent, posted, or connected to Meta or a bank.</p>',
 account:'<p><strong>Preet Bansal</strong> · Owner preview</p><nav class="modal-nav" aria-label="Account options"><a href="#settings">'+icon('settings')+'Settings</a></nav>',
 palette:'<div class="palette-list">'+Object.entries(palettes).map(([name,colors])=>'<button data-palette-choice="'+name+'" '+(name===state.palette?'aria-pressed="true"':'aria-pressed="false"')+'><span>'+colors.map(c=>'<i style="background:'+c+'"></i>').join('')+'</span>'+name+'</button>').join('')+'</div>'
 }[kind];
 dialog.showModal();
 if(kind==='search'){
  const input=$('#search-pages');input.focus();
  input.addEventListener('input',()=>{let n=0;body.querySelectorAll('[data-page]').forEach(a=>{a.hidden=!a.textContent.toLowerCase().includes(input.value.trim().toLowerCase());if(!a.hidden)n++;});$('#no-results').hidden=n!==0;});
  input.addEventListener('keydown',e=>{if(e.key==='Enter'){const hit=body.querySelector('[data-page]:not([hidden])');if(hit)hit.click();}});
 }
 body.querySelectorAll('a').forEach(a=>a.onclick=()=>dialog.close());
 body.querySelectorAll('[data-palette-choice]').forEach(b=>b.onclick=()=>{dialog.close();setAppearance({palette:b.dataset.paletteChoice});});
}
document.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>open(b.dataset.open));
dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close();});
document.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'&&!document.querySelector('dialog[open]')){e.preventDefault();open('search');}});
document.querySelector('.skip').addEventListener('click',e=>{e.preventDefault();main.focus();});
window.addEventListener('hashchange',()=>render());
theme();render(true,false);
