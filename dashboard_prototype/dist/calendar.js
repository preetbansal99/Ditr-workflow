// Browser-only sample calendar. No background timers, storage, payments, or notifications.
const day = (y,m,d) => new Date(y,m,d,12);
const iso = date => [date.getFullYear(), String(date.getMonth()+1).padStart(2,'0'), String(date.getDate()).padStart(2,'0')].join('-');
const parseDay = str => {const [y,m,d] = str.split('-').map(Number); return day(y,m-1,d);};
const today = () => {const now = new Date(); return day(now.getFullYear(),now.getMonth(),now.getDate());};
const dateLabel = (d,opts) => d.toLocaleDateString('en-GB',opts);
const shortDate = date => dateLabel(date,{month:'short',day:'numeric'});
const compactINR = new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',minimumFractionDigits:0,maximumFractionDigits:2});
const esc = str => String(str).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[ch]);
const types = ['Bill','Fee','Follow-up','Subscription','Reminder','Class'];
const signs = [-1,1,0,-1,0,0];
const colors = ['teal','jade','coral','gold','gold','teal'];
const lines = [
  'M6 3h12v18l-3-2-3 2-3-2-3 2z M9 8h6M9 12h4',
  'M5 5h14v14H5zM9 10l3 3 3-3M12 7v6M9 16h6',
  'M3 5h13m-4-4 4 4-4 4M21 17H8m4-4-4 4 4 4',
  'M4 11a8 8 0 0 1 13-5l3 3M20 4v5h-5M20 13a8 8 0 0 1-13 5l-3-3m0 5v-5h5',
  'M5 16h14l-2-4V9a5 5 0 0 0-10 0v3zm5 3q2 3 4 0',
  'M2 8l10-5 10 5-10 5zM6 11v6q6 5 12 0v-6M22 8v7'
];
const svg = path => '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+path+'"/></svg>';
const events = [];
let selected = today();
const start = selected;
const addSample = (n,time,title,kind,amount) => events.push({date:iso(day(start.getFullYear(),start.getMonth(),n)),time,title,kind,amount});
[
  [3,'09:00','Studio rent',0,10500],
  [4,'12:00','Siddharth · fee due',1,6000],
  [5,'10:30','Tanya · fee due',1,6000],
  [7,'09:00','Tools renewal',3,990],
  [8,'12:00','Kabir · instalment',1,6000],
  [10,'16:00','Design workshop',5,0],
  [13,'09:00','Anaya · instalment',1,6000],
  [13,'16:30','Check fee register',4,0],
  [14,'10:00','Prepare class notes',4,0],
  [15,'11:30','Diya · course call',2,0],
  [15,'12:00','Nikhil · follow-up',2,0],
  [16,'12:00','Nikhil · fee due',1,6000],
  [17,'15:45','Electricity bill',0,1400],
  [17,'17:30','Review leads',4,0],
  [18,'11:00','Diya · fee due',1,6000],
  [20,'09:00','Hosting renewal',0,650],
  [22,'14:30','Portfolio review',2,0],
  [25,'10:00','Holiday break',4,0],
  [28,'15:00','Demo class',5,0],
  [new Date(start.getFullYear(),start.getMonth()+1,0).getDate(),'17:00','Check statements',4,0],
  [new Date(start.getFullYear(),start.getMonth()+1,0).getDate()+3,'09:00','Studio rent',0,10500],
  [new Date(start.getFullYear(),start.getMonth()+1,0).getDate()+8,'12:00','Fee instalment',1,5000]
].forEach(row => addSample(...row));
if (!events.some(e => e.date === iso(start))) {
  addSample(start.getDate(),'11:00','Course enquiry',2,0);
  addSample(start.getDate(),'16:30','Check fee register',4,0);
}
const byTime = (a,b) => (a.date+a.time).localeCompare(b.date+b.time);
const signed = e => e.amount*signs[e.kind];
const shortAmount = n => (n>0?'+':'') + compactINR.format(n);
const dated = (date, opts) => dateLabel(date,{day:'numeric',month:'short',...opts});
const eventText = e => esc(e.title);

function dayGrid() {
  const y=selected.getFullYear(),m=selected.getMonth();
  const shift = (day(y,m,1).getDay()+6)%7;
  const current=iso(today()), active=iso(selected);
  const net=events.filter(e=>e.date.slice(0,7)===active.slice(0,7)).reduce((sum,e)=>sum+signed(e),0);
  const cells=Array.from({length:42},(_,i)=>{
    const d=day(y,m,i+1-shift),key=iso(d), entries=events.filter(e=>e.date===key).sort(byTime);
    const labels=entries.slice(0,2).map((e,j)=>'<span class="dc-tag dc-'+colors[e.kind]+'">'+(j===1&&entries.length>2?'+'+(entries.length-1)+' more':eventText(e))+'</span>').join('');
    const aria=dated(d,{weekday:'long',year:'numeric'})+(entries.length?', '+entries.length+' scheduled':'');
    return '<button type="button" class="dc-cell'+(m!==d.getMonth()?' dc-other':'')+'" data-dc-date="'+key+'" aria-label="'+aria+'" aria-pressed="'+(key===active)+'" tabindex="'+(key===active?'0':'-1')+'"'+(key===current?' aria-current="date"':'')+'><span class="dc-num">'+d.getDate()+'</span><span class="dc-tags">'+labels+'</span></button>';
  }).join('');
  return `<div class="dc-top">
    <div><h2 aria-live="polite">${dateLabel(selected,{month:'short',year:'numeric'})}</h2>
    <p>Net scheduled: <b class="${net<0?'dc-negative':net>0?'dc-positive':''}">${shortAmount(net)}</b></p></div>
    <div class="dc-controls"><button type="button" data-dc-nav="today">Today</button><button type="button" aria-label="Previous month" data-dc-nav="-1">${svg('M15 6l-6 6 6 6')}</button><button type="button" aria-label="Next month" data-dc-nav="1">${svg('M9 6l6 6-6 6')}</button></div>
    </div><div class="dc-week" aria-hidden="true">${['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map(d=>'<span>'+d+'</span>').join('')}</div>
    <div class="dc-grid" role="group" aria-label="Choose a day. Use arrow keys to move.">${cells}</div>`;
}

function eventRows() {
  const items=events.filter(e=>e.date===iso(selected)).sort(byTime);
  return `<h2>${dated(selected,{weekday:'short'})}</h2><p>${items.length?items.length+' item'+(items.length===1?'':'s')+' scheduled':'Nothing scheduled'}</p>
  <div class="dc-list">${items.length?items.map(e=>`<div class="dc-entry"><span class="dc-token dc-${colors[e.kind]}">${svg(lines[e.kind])}</span><span class="dc-label"><b title="${eventText(e)}">${eventText(e)}</b><small>${e.time} · ${types[e.kind]}</small></span><b>${signed(e)?shortAmount(signed(e)):''}</b></div>`).join(''):'<p class="dc-empty">Add a reminder for this day.</p>'}</div>`;
}

function formMarkup() {
  return `<form class="dc-form" autocomplete="off">
    <input type="text" name="subject" placeholder="Add a reminder or bill…" aria-label="Event name" maxlength="64" required>
    <div class="dc-fields"><input type="time" name="at" aria-label="Event time" value="09:00" required><input type="number" name="amount" placeholder="₹ amount" aria-label="Amount in rupees for bills, fees or subscriptions" min="0.01" max="99999999" step="0.01" disabled></div>
    <div class="dc-kinds" role="radiogroup" aria-label="Event type">${types.map((v,i)=>`<label><input type="radio" name="kind" value="${i}" ${i===4?'checked':''}><span>${v}</span></label>`).join('')}</div>
    <button class="dc-add" type="submit" disabled>${svg('M12 5v14M5 12h14')} Add to ${shortDate(selected)}</button>
    <small class="dc-feedback" role="status">Preview only. No reminders will be sent.</small>
  </form>`;
}

function upcoming() {
  const items=events.filter(e=>e.date>=iso(today())).sort(byTime).slice(0,4);
  return '<h3>Coming up next</h3>'+items.map(e=>{
    const d=parseDay(e.date);
    return `<button type="button" class="dc-next" data-dc-jump="${e.date}"><span class="dc-badge">${d.getDate()}<small>${dateLabel(d,{month:'short'})}</small></span><span class="dc-label"><b title="${eventText(e)}">${eventText(e)}</b><small>${dateLabel(d,{weekday:'short'})} · ${e.time}</small></span><b>${signed(e)?shortAmount(signed(e)):''}</b></button>`;
  }).join('');
}

export function calendar() {
  return `<div class="ditr-calendar"><div class="dc-layout">
    <section class="dc-month" aria-label="Month view">${dayGrid()}</section>
    <div class="dc-side"><section class="dc-day" aria-label="Day details"><div aria-live="polite" class="dc-summary">${eventRows()}</div>${formMarkup()}</section>
    <section class="dc-upcoming" aria-label="Upcoming events">${upcoming()}</section></div>
  </div></div>`;
}

export function bindCalendar(root) {
  const host=root.querySelector('.ditr-calendar');
  if(!host||host.dataset.bound) return;
  host.dataset.bound='true';
  const form=host.querySelector('.dc-form'), fields=form.elements, add=form.querySelector('.dc-add');
  const update=()=>{
    fields.amount.disabled=!signs[Number(fields.kind.value)];
    fields.amount.required=!fields.amount.disabled;
    add.disabled=!(fields.subject.value.trim() && fields.at.value && fields.amount.validity.valid);
  };
  const refresh = (d, focus) => {
    selected=d;
    host.querySelector('.dc-month').innerHTML=dayGrid();
    host.querySelector('.dc-summary').innerHTML=eventRows();
    host.querySelector('.dc-upcoming').innerHTML=upcoming();
    add.innerHTML=svg('M12 5v14M5 12h14')+' Add to '+shortDate(d);
    host.querySelector('.dc-feedback').textContent='Preview only. No reminders will be sent.';
    if(focus) host.querySelector(focus)?.focus({preventScroll:true});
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
    if(dcNav) refresh(dcNav==='today'?today():step(Number(dcNav)),'[data-dc-nav="'+dcNav+'"]');
  });
  host.addEventListener('keydown',e=>{
    if(!e.target.closest('[data-dc-date]')||e.altKey||e.ctrlKey||e.metaKey) return;
    const days = {ArrowRight:1,ArrowLeft:-1,ArrowUp:-7,ArrowDown:7}[e.key];
    const months = {PageUp:-1,PageDown:1}[e.key];
    if (!days&&!months) return;
    e.preventDefault();
    refresh(months?step(months):day(selected.getFullYear(),selected.getMonth(),selected.getDate()+days), '.dc-cell[aria-pressed="true"]');
  });
  form.addEventListener('input',update);
  form.addEventListener('change',update);
  form.addEventListener('submit',e=>{
    e.preventDefault();
    update();
    if(add.disabled||!form.reportValidity())return;
    events.push({date:iso(selected),time:fields.at.value,title:fields.subject.value.trim(),kind:Number(fields.kind.value),amount:fields.amount.disabled?0:Number(fields.amount.value)});
    form.reset(); update(); refresh(selected);
    host.querySelector('.dc-feedback').textContent='Added to this preview. No reminder was sent.';
    fields.subject.focus({preventScroll:true});
  });
}
