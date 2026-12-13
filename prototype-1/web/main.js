import {icon} from './icons.js';
import * as overview from './overview.js';
import * as activity from './activity.js';
import * as leads from './leads.js';
import * as calendar from './calendar.js';
import * as fees from './fees.js';
import * as settings from './settings.js';
const $=s=>document.querySelector(s);
import * as inbox from './inbox.js';
import {getJSON,token,esc} from './common.js';
const labels={overview:'Overview',activity:'Activity',leads:'Leads',inbox:'Inbox',calendar:'Schedule',fees:'Fees',ads:'Ads',settings:'Settings'};
const modules={overview,activity,leads,inbox,calendar,fees,ads:activity,settings};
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
 const update=()=>{Object.assign(state,changes);theme();store();if(redraw&&route==='settings'&&currentView)draw(currentView,false);};
 if(Object.hasOwn(changes,'reduced')) update(); else animate(update,event);
}
const settingsAPI=()=>({...state,setTheme:(theme,event)=>setAppearance({theme},true,event),setPalette:(palette,event)=>Object.hasOwn(palettes,palette)&&setAppearance({palette},true,event),setReduced:reduced=>setAppearance({reduced}),replay:()=>{dialog.close(); if(route==='overview')render(true,false);else location.hash='overview';}});
const view=$('#view');
let generation=0, currentView=null;
const motionOK=()=>!state.reduced && !matchMedia('(prefers-reduced-motion: reduce)').matches;

function showDetails(title,body) {
  $('#modal-title').textContent=title;
  $('#modal-body').innerHTML=body;
  if (!dialog.open) dialog.showModal();
  return $('#modal-body');
}

function draw(data,entrance) {
  const section=modules[route];
  const frame=document.createElement('div');
  // Replace the entire view so a listener belonging to an earlier visit can't
  // update a later session or run a mutation twice.
  frame.className='view-frame';
  frame.innerHTML=section[route](data);
  view.replaceChildren(frame);
  const hour=Number(new Intl.DateTimeFormat('en-GB',{hour:'numeric',hourCycle:'h23',timeZone:'Asia/Kolkata'}).format(new Date()));
  $('#title').textContent=route==='overview'?'Good '+(hour<12?'morning':hour<17?'afternoon':'evening')+', Preet':data.title || labels[route];
  $('#subtitle').textContent=data.subtitle || '';
  const bind=section['bind'+route[0].toUpperCase()+route.slice(1)];
  if (route==='settings') settings.bindSettings(frame,settingsAPI());
  else bind?.(frame,data,showDetails);
  if(entrance && motionOK()){
    main.classList.remove('enter');
    void main.offsetWidth;
    main.classList.add('enter');
  }
}
async function render(entrance=true,focus=true){
  const seq=++generation;
  if (dialog.open) dialog.close();
  const next=location.hash.slice(1);
  route=Object.hasOwn(labels,next)?next:'overview';
  currentView=null;
  document.title=labels[route]+' · DITR Flow';
  $('#title').textContent=labels[route];
  $('#subtitle').textContent='Loading workspace…';
  view.replaceChildren();
  view.setAttribute('aria-busy','true');
  document.querySelectorAll('nav a').forEach(a=>a.getAttribute('href')==='#'+route ? a.setAttribute('aria-current','page') : a.removeAttribute('aria-current'));
  const nav=$('.primary'), active=nav.querySelector('[aria-current]');
  if (active && nav.scrollWidth>nav.clientWidth) {
    nav.scrollLeft+=active.getBoundingClientRect().left-nav.getBoundingClientRect().left-(nav.clientWidth-active.offsetWidth)/2;
  }
  if(focus){window.scrollTo(0,0);main.focus({preventScroll:true});}
  try {
    const data=await getJSON(route==='inbox'?'/api/inbox':'/api/view/'+route);
    if (seq!==generation) return;
    if (route==='inbox') {
      if(data.mode!=='simulation'||!Array.isArray(data.messages)) throw new Error('invalid-inbox');
      data.title='WhatsApp inbox';
      data.subtitle='Review incoming messages and draft a reply. Simulation only: nothing goes to WhatsApp.';
    } else if(!Array.isArray(data.rows)||!Array.isArray(data.columns)||!Array.isArray(data.stats)) {
      throw new Error('invalid-view');
    }
    draw(data,entrance);
    currentView=data;
  } catch(error) {
    if (seq!==generation) return;
    const login=error.message==='signed-out';
    $('#subtitle').textContent=login?'Your owner session has expired.':'Couldn’t open this view.';
    view.innerHTML=login?'<a class="action" href="/login">Sign in again</a>':'<button type="button" class="action">Try again</button>';
    if(!login)view.querySelector('button').onclick=()=>render(false);
  } finally {
    if (seq===generation) view.removeAttribute('aria-busy');
  }
}

$('.sections').innerHTML=Object.entries(labels).map(([key,name])=>'<a href="#'+key+'" aria-label="'+name+'" title="'+name+'">'+icon(key)+'</a>').join('');
document.querySelectorAll('.theme button').forEach(b=>{
  b.innerHTML=icon(b.dataset.themeButton);
  b.onclick=event=>setAppearance({theme:b.dataset.themeButton},true,event);
});
for (const b of document.querySelectorAll('.utility button')) b.innerHTML=icon(b.dataset.open);

const titles={search:'Search dashboard',updates:'Follow-up reminders',help:'Workspace tools',account:'Your workspace',palette:'Color palette'};
const workflows=[['/leads','Add or update leads','leads'],['/drafts','Draft replies','inbox'],['/ledger','Record fees and expenses','fees'],['/scan','Review receipt image','fees'],['/ads','Manage campaigns','ads'],['/tools','ChatGPT tools','settings']];
const workflowLinks=workflows.map(([link,label,mark])=>'<a data-page href="'+link+'">'+icon(mark)+label+'</a>').join('');
const navLinks=Object.entries(labels).map(([key,name])=>'<a data-page href="#'+key+'">'+icon(key)+name+'</a>').join('');
async function reminders(body){
  const list=body.querySelector('[data-reminders]');
  try {
    const data=await getJSON('/api/view/calendar');
    const due=data.rows.filter(r=>r.followup<=data.as_of);
    list.innerHTML=due.length ? '<p>'+due.length+' due through today.</p>'+due.slice(0,5).map(r=>
      '<p><b>'+esc(r.name)+'</b> · '+esc(r.course)+'<br>'+esc(r.followup)+'</p>').join('') : '<p>No follow-ups due today.</p>';
  } catch { list.textContent='Could not load your schedule.'; }
}
function open(kind) {
  if(dialog.open)return;
  showDetails(titles[kind],{
    search:'<label class="sr" for="search-pages">Filter pages and actions</label><input id="search-pages" placeholder="Search pages and actions…" autocomplete="off"><nav aria-label="Search results" class="modal-nav">'+navLinks+workflowLinks+'</nav><p id="no-results" hidden>No matching pages.</p>',
    updates:'<div role="status" data-reminders>Checking schedule…</div><a class="action" href="#calendar">Open schedule</a>',
    help:'<p>Use sample data. Check receipts before verifying fees. Messages and ad budgets here are not live.</p><nav class="modal-nav" aria-label="Workflow tools">'+workflowLinks+'</nav>',
    account:'<p><strong>Preet Bansal</strong> · Owner</p><nav class="modal-nav" aria-label="Account options"><a href="#settings">'+icon('settings')+'Settings</a><a href="/backup" download>'+icon('fees')+'Download backup</a></nav><form action="/logout" method="post" id="logout"><input type="hidden" name="csrf"><button class="action">Sign out</button><p role="status"></p></form>',
    palette:'<div class="palette-list">'+Object.entries(palettes).map(([name,colors])=>'<button data-palette-choice="'+name+'" aria-pressed="'+(name===state.palette)+'"><span>'+colors.map(()=>'<i></i>').join('')+'</span>'+name+'</button>').join('')+'</div>'
  }[kind]);
  const body=$('#modal-body');
  if(kind==='search'){
    const input=$('#search-pages');
    input.focus();
    input.oninput=()=>{
      let count=0;
      body.querySelectorAll('[data-page]').forEach(a=>{
        a.hidden=!a.textContent.toLowerCase().includes(input.value.trim().toLowerCase());
        if(!a.hidden)count++;
      });
      $('#no-results').hidden=count!==0;
    };
    input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();body.querySelector('[data-page]:not([hidden])')?.click();}};
  }
  if(kind==='account'){
    const form=$('#logout');
    form.onsubmit=async event=>{
      event.preventDefault();
      const button=form.querySelector('button');
      button.disabled=true;
      try {
        form.elements.csrf.value=await token();
        if(form.isConnected)form.submit();
      } catch {
        button.disabled=false;
        form.querySelector('[role=status]').textContent='Unable to sign out. Reload and try again.';
      }
    };
  }
  if(kind==='updates') reminders(body);
  body.querySelectorAll('[data-palette-choice]').forEach(b=>{
    b.querySelectorAll('i').forEach((swatch,i)=>swatch.style.backgroundColor=palettes[b.dataset.paletteChoice][i]);
    b.onclick=()=>{dialog.close();setAppearance({palette:b.dataset.paletteChoice});};
  });
}
document.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>open(b.dataset.open));
dialog.addEventListener('click',e=>{if(e.target===dialog||e.target.closest('a'))dialog.close();});
dialog.addEventListener('close',()=>{if(!dialog.open)$('#modal-body').replaceChildren();});
document.addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'&&!document.querySelector('dialog[open]')){e.preventDefault();open('search');}});
document.querySelector('.skip').addEventListener('click',e=>{e.preventDefault();main.focus();});
window.addEventListener('hashchange',()=>render());
window.addEventListener('workspace:changed',()=>render(false,false));
// A back/forward cache restore after an owner form must not replay old totals.
window.addEventListener('pageshow',event=>{if(event.persisted)render(false,false);});
theme();
render(true,false);
