import {esc,metrics} from './common.js';
import {editScheduled} from './leads.js';

const day = (y,m,d) => new Date(y,m,d,12);
const iso = date => [date.getFullYear(), String(date.getMonth()+1).padStart(2,'0'), String(date.getDate()).padStart(2,'0')].join('-');
const parseDay = str => {const [y,m,d] = str.split('-').map(Number); return day(y,m-1,d);};

const dateLabel=(d,opts)=>d.toLocaleDateString('en-GB',opts);
const dated=(date,opts)=>dateLabel(date,{day:'numeric',month:'short',...opts});
const svg = path => '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+path+'"/></svg>';
const color=e=>e.status==='Overdue'?'coral':e.status==='Today'?'gold':'jade';
function dayGrid(selected,events,current) {
  const y=selected.getFullYear(),m=selected.getMonth();
  const shift = (day(y,m,1).getDay()+6)%7;
  const active=iso(selected);
  const count=events.filter(e=>e.followup.slice(0,7)===active.slice(0,7)).length;
  const cells=Array.from({length:42},(_,i)=>{
    const d=day(y,m,i+1-shift),key=iso(d), entries=events.filter(e=>e.followup===key);
    const labels=entries.slice(0,2).map((e,j)=>'<span class="dc-tag dc-'+color(e)+'">'+(j===1&&entries.length>2?'+'+(entries.length-1)+' more':esc(e.name))+'</span>').join('');
    const aria=dated(d,{weekday:'long',year:'numeric'})+(entries.length?', '+entries.length+' scheduled':'');
    return '<button type="button" class="dc-cell'+(m!==d.getMonth()?' dc-other':'')+'" data-dc-date="'+key+'" aria-label="'+aria+'" aria-pressed="'+(key===active)+'" tabindex="'+(key===active?'0':'-1')+'"'+(key===current?' aria-current="date"':'')+'><span class="dc-num">'+d.getDate()+'</span><span class="dc-tags">'+labels+'</span></button>';
  }).join('');
  return `<div class="dc-top">
    <div><h2 aria-live="polite">${dateLabel(selected,{month:'short',year:'numeric'})}</h2>
    <p>${count} follow-ups this month</p></div>
    <div class="dc-controls"><button type="button" data-dc-nav="today">Today</button><button type="button" aria-label="Previous month" data-dc-nav="-1">${svg('M15 6l-6 6 6 6')}</button><button type="button" aria-label="Next month" data-dc-nav="1">${svg('M9 6l6 6-6 6')}</button></div>
    </div><div class="dc-week" aria-hidden="true">${['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map(d=>'<span>'+d+'</span>').join('')}</div>
    <div class="dc-grid" role="group" aria-label="Choose a day. Use arrow keys to move.">${cells}</div>`;
}


function dayEntries(selected,events){
  const items=events.filter(e=>e.followup===iso(selected));
  return `<h2>${dated(selected,{weekday:'short'})}</h2><p>${items.length} scheduled</p>
  <div class="dc-list">${items.map(e=>`<button type="button" class="dc-entry" data-entry="${esc(e.id)}">
    <span class="dc-token dc-${color(e)}">${svg('M3 5h13m-4-4 4 4-4 4M21 17H8m4-4-4 4 4 4')}</span>
    <span class="dc-label"><b>${esc(e.name)}</b><small>${esc(e.course)} · ${esc(e.stage)}</small></span><b>${esc(e.status)}</b></button>`).join('')||'<p class="dc-empty">No follow-ups on this day.</p>'}</div>`;
}
function agenda(events){
  return '<h3>Follow-up queue</h3>'+ (events.map(e=>{
    const d=parseDay(e.followup);
    return `<button type="button" class="dc-next" data-dc-jump="${esc(e.followup)}"><span class="dc-badge">${d.getDate()}<small>${dateLabel(d,{month:'short'})}</small></span><span class="dc-label"><b>${esc(e.name)}</b><small>${esc(e.course)}</small></span><b>${esc(e.status)}</b></button>`;
  }).join('') || '<p>Nothing scheduled.</p>');
}
export function calendar(data){
  const date=parseDay(data.as_of);
  return metrics(data.stats,['calendar','activity','calendar','leads'])+`
    <div class="ditr-calendar"><div class="dc-layout">
      <section class="dc-month" aria-label="Month view">${dayGrid(date,data.rows,data.as_of)}</section>
      <div class="dc-side">
        <section class="dc-day" aria-label="Day details"><div aria-live="polite" class="dc-summary">${dayEntries(date,data.rows)}</div>
          <a class="action" href="#leads">Schedule a lead</a>
        </section>
        <section class="dc-upcoming" aria-label="Follow-up queue">${agenda(data.rows)}</section>
      </div>
    </div></div>`;
}
export function bindCalendar(root,data,show){
  const host=root.querySelector('.ditr-calendar');
  let selected=parseDay(data.as_of);
  function refresh(d,focus){
    selected=d;
    host.querySelector('.dc-month').innerHTML=dayGrid(selected,data.rows,data.as_of);
    host.querySelector('.dc-summary').innerHTML=dayEntries(selected,data.rows);
    host.querySelector(focus)?.focus({preventScroll:true});
  }
  host.querySelector('.dc-summary').onclick=e=>{
    const entry=e.target.closest('[data-entry]');
    if(entry)editScheduled(data.rows.find(r=>r.id===+entry.dataset.entry),show);
  };
  const step = n => {
    const y=selected.getFullYear(), m=selected.getMonth()+n;
    return day(y,m,Math.min(selected.getDate(),day(y,m+1,0).getDate()));
  };
  host.addEventListener('click',e=>{
    const button=e.target.closest('button');
    if (!button) return;
    const {dcDate,dcNav,dcJump}=button.dataset;
    if(dcDate||dcJump) refresh(parseDay(dcDate||dcJump),'.dc-cell[aria-pressed="true"]');
    if(dcNav) refresh(dcNav==='today'?parseDay(data.as_of):step(Number(dcNav)),'[data-dc-nav="'+dcNav+'"]');
  });
  host.addEventListener('keydown',e=>{
    if(!e.target.closest('[data-dc-date]')||e.altKey||e.ctrlKey||e.metaKey) return;
    const days = {ArrowRight:1,ArrowLeft:-1,ArrowUp:-7,ArrowDown:7}[e.key];
    const months = {PageUp:-1,PageDown:1}[e.key];
    if (!days&&!months) return;
    e.preventDefault();
    refresh(months?step(months):day(selected.getFullYear(),selected.getMonth(),selected.getDate()+days), '.dc-cell[aria-pressed="true"]');
  });

}
