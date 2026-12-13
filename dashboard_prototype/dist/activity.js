// Self-contained synthetic ledger for the preview. Nothing is connected or posted.
const complete = 'Completed', pending = 'Pending', progress = 'In Progress';
const filters = ['All', complete, pending, progress];
const samples = [
  [13, '03:45 PM', 'Tuition received',   'Anaya Rao',        6000, complete, 'fee'],
  [13, '11:30 AM', 'Printing estimate',  'Paper & Ink',      8500, pending,  'expense'],
  [12, '05:40 PM', 'Meta ad spend',      'December ads',     3820, complete, 'ad'],
  [12, '02:15 PM', 'Workshop supplies',  'Workshop Studio',  6000, progress, 'expense'],
  [12, '10:20 AM', 'Tuition received',   'Rohan Patel',      6000, complete, 'fee'],
  [11, '03:30 PM', 'Tuition received',   'Sana Khan',        6000, complete, 'fee'],
  [11, '11:00 AM', 'Venue reservation',  'Orbit Hall',       7500, pending,  'expense'],
  [10, '04:45 PM', 'Tuition received',   'Aarav Shah',       6000, complete, 'fee'],
  [10, '09:15 AM', 'Office supplies',    'Paper & Ink',      2200, complete, 'expense'],
  [ 9, '06:00 PM', 'Tuition received',   'Ishita Jain',      6000, complete, 'fee'],
  [ 9, '02:10 PM', 'Course materials',   'Learn Press',      8000, progress, 'expense'],
  [ 8, '02:50 PM', 'Tuition received',   'Kabir Arora',      6000, complete, 'fee'],
  [ 8, '10:35 AM', 'Software licences',  'Class Tools',      2980, complete, 'expense'],
  [ 7, '04:40 PM', 'Tuition received',   'Meera Iyer',       6000, complete, 'fee'],
  [ 7, '12:05 PM', 'Design estimate',    'River Studio',     5000, pending,  'expense'],
  [ 6, '11:15 AM', 'Tuition received',   'Dev Kapoor',       6000, complete, 'fee'],
  [ 4, '04:20 PM', 'Workbooks',          'Learn Press',      1800, complete, 'expense'],
  [ 1, '10:10 AM', 'Classroom internet', 'Airline Networks', 1200, complete, 'expense']
];
export const records = samples.map(([day, time, name, person, price, status, category], i) => ({
  id: 'INV_' + String(76 - i).padStart(6, '0'), name, person, price, status, category,
  date: `${String(day).padStart(2,'0')} Dec, 2026 ${time}`, order: samples.length - i
}));
const format = new Intl.NumberFormat('en-IN');
export const money = n => '₹' + format.format(n);
const sum = list => list.reduce((n, row) => n + row.price, 0);
const settled = records.filter(row => row.status === complete);
const waiting = records.filter(row => row.status !== complete);
const metrics = [
  ['list', 'Transactions', records.length, '+12%', 'vs November'],
  ['in', 'Money in', sum(settled.filter(r => r.category === 'fee')), '+8%', 'This month'],
  ['out', 'Money out', sum(settled.filter(r => r.category !== 'fee')), '−5%', 'This month'],
  ['clock', 'Awaiting', waiting.length, '', money(sum(waiting)) + ' on hold']
];
const glyph = name => {
  const path = {
    list:'M5 3h14v18l-3.5-2-3.5 2-3.5-2L5 21ZM9 8h6m-6 4h6',
    in:'M12 3v17m-7-7 7 7 7-7',
    out:'M5 19 19 5M6 5h13v13',
    clock:'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0ZM12 7v5l3.5 2',
    search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6',
    download:'M12 3v12m-5-5 5 5 5-5M3 16v4h18v-4',
    chevron:'M6 9l6 6 6-6',
    fee:'m2 9 10-5 10 5-10 5ZM6 11v5q6 5 12 0v-5m3-1v7',
    expense:'M4 5h14v4H4q-4-2 0-4Zm-2 2v11q0 2 2 2h17V9M21 12h-6v5h6',
    ad:'M3 9h5l11-5v16L8 15H3zM7 15l2 5h3l-2-4',
    close:'m6 6 12 12M18 6 6 18'
  }[name];
  return `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`;
};
const mood = row => ['ok','wait','busy'][filters.indexOf(row.status)-1];
const badge = row => `<span class="ac-category ac-${row.category}">${glyph(row.category)}</span>`;
const status = row => `<span class="ac-status ac-${mood(row)}">${row.status}</span>`;
const amount = (n,i) => i===1||i===2 ? money(n) : String(n);
const oneRow = row => `<tr data-key="${row.id}">
  <td class="ac-check"><label><input type="checkbox" aria-label="Select ${row.id}"></label></td>
  <td class="ac-id">${row.id}</td>
  <td class="ac-name"><button type="button" data-detail="${row.id}" aria-label="View ${row.name} for ${row.person}">${badge(row)}${row.name}</button></td>
  <td class="ac-price">${money(row.price)}</td>
  <td class="ac-status-col">${status(row)}</td>
  <td class="ac-date">${row.date}</td>
  <td class="ac-more"><button type="button" data-detail="${row.id}" aria-label="Details for ${row.id}">•••</button></td>
</tr>`;
const sortHead = (label,key) => `<th scope="col" aria-sort="${key==='order'?'descending':'none'}"><button type="button" data-sort="${key}">${label}${glyph('chevron')}</button></th>`;
export function activity() {
  return `<div class="ac-wrap">
    <div class="ac-summary">${metrics.map(([icon,label,n,trend,hint],i)=>`<article style="--ac-step:${i}">
      <div><span class="ac-badge ac-${icon}">${glyph(icon)}</span><span>${label}</span></div>
      <strong><span aria-hidden="true" data-val="${i}">${amount(n,i)}</span><span class="sr">${amount(n,i)}</span></strong>
      <small>${trend ? `<b class="${i===2?'ac-minus':'ac-plus'}">${trend}</b>` : ''}${hint}</small>
    </article>`).join('')}</div>
    <div class="ac-grid">
      <section class="ac-table" aria-label="Transactions">
        <div class="ac-toolbar">
          <div class="ac-filters" role="group" aria-label="Filter by status">
            ${filters.map((f,i)=>`<button type="button" data-choice="${i}" aria-pressed="${!i}">${f}<b>${i ? records.filter(r=>r.status===f).length : records.length}</b></button>`).join('')}
          </div>
          <label class="ac-search">${glyph('search')}<input type="search" placeholder="Search" aria-label="Search transactions"></label>
          <button type="button" class="ac-export">Export ${glyph('download')}</button>
        </div>
        <div class="ac-table-frame">
          <table aria-label="Activity records">
            <thead><tr>
              <th class="ac-check" scope="col"><label><input type="checkbox" aria-label="Select all visible transactions" data-all></label></th>
              <th scope="col">Order ID</th><th scope="col">Activity</th>${sortHead('Amount','price')}<th scope="col">Status</th>${sortHead('Date','order')}<th scope="col"><span class="sr">Details</span></th>
            </tr></thead>
            <tbody>${records.map(oneRow).join('')}</tbody>
          </table>
          <div class="ac-empty" hidden>No matching activity. <button type="button" data-reset>Clear filters</button></div>
        </div>
        <div class="ac-count" role="status">18 transactions</div>
      </section>
      <aside class="ac-feed" aria-label="Recent activity"><h2>Latest activity</h2>
        ${records.slice(0,6).map(r=>`<button type="button" data-detail="${r.id}" class="ac-${mood(r)}"><i></i>${badge(r)}<span><strong>${r.name}</strong><small>${r.date}</small></span><b>${r.status===complete?(r.category==='fee'?'+':'−'):''}${money(r.price)}</b></button>`).join('')}
      </aside>
    </div>
    <dialog class="ac-detail" aria-labelledby="ac-title"><div class="ac-content"><button type="button" aria-label="Close transaction details" data-close>${glyph('close')}</button><div data-info></div></div></dialog>
  </div>`;
}
function animateTotals(box) {
  const prefersReduced = matchMedia('(prefers-reduced-motion: reduce)');
  if (prefersReduced.matches || document.documentElement.dataset.motion==='off') return;
  const numbers = [...box.querySelectorAll('[data-val]')];
  const start = performance.now();
  function step(now) {
    if (!box.isConnected) return;
    const instant = prefersReduced.matches || document.documentElement.dataset.motion==='off';
    const elapsed = now - start;
    numbers.forEach((el,i)=>{
      const t = instant ? 1 : Math.max(0,Math.min(1,(elapsed-235-i*60)/1510));
      const value = amount(Math.round(metrics[i][2]*(1-Math.pow(1-t,3))),i);
      if(el.textContent!==value)el.textContent=value;
    });
    if (!instant && elapsed < 1950) requestAnimationFrame(step);
  }
  step(start);
}
function exportCsv(rows) {
  const body = [['Order ID','Activity','Name','Amount (INR)','Status','Date (IST)'], ...rows.map(r=>[r.id,r.name,r.person,r.price,r.status,r.date])];
  const csv = body.map(row=>row.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(',')).join('\r\n');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
  link.download='ditr-sample-activity.csv';
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
}
export function bindActivity(root) {
  const box=root.querySelector('.ac-wrap');
  const $=s=>box.querySelector(s), $$=s=>[...box.querySelectorAll(s)];
  const checkAll=$('[data-all]'), tbody=$('tbody'), search=$('input[type="search"]'), download=$('.ac-export');
  const dialog=$('.ac-detail'), selected=new Set();
  let filter=0, field='order', direction=-1, rows=records.slice();
  const selection = () => {
    const n=selected.size;
    checkAll.indeterminate=n>0&&n<rows.length;
    checkAll.checked=n>0&&n===rows.length;
    checkAll.disabled=download.disabled=!rows.length;
    for(const tr of $$('tr[data-key]')){
      const on=selected.has(tr.dataset.key);
      tr.classList.toggle('ac-selected',on);
      tr.querySelector('input').checked=on;
    }
    download.textContent=n?`Export (${n}) `:'Export ';
    download.insertAdjacentHTML('beforeend',glyph('download'));
    $('.ac-count').textContent=`${rows.length} transaction${rows.length===1?'':'s'}${n?' · '+n+' selected':''}`;
  };
  const refresh=(reset=true)=>{
    if(reset)selected.clear();
    const q=search.value.trim().toLowerCase();
    rows=records.filter(r=> (!filter||r.status===filters[filter]) && [r.id,r.name,r.person,r.price,money(r.price),r.status,r.date].join(' ').toLowerCase().includes(q))
      .sort((a,b)=>(a[field]-b[field])*direction);
    for(const b of $$('[data-choice]'))b.setAttribute('aria-pressed',String(+b.dataset.choice===filter));
    for(const b of $$('[data-sort]'))b.closest('th').setAttribute('aria-sort',b.dataset.sort===field?(direction===1?'ascending':'descending'):'none');
    tbody.innerHTML=rows.map(oneRow).join('');
    $('.ac-empty').hidden=rows.length>0;
    selection();
  };
  search.addEventListener('input',()=>refresh());
  checkAll.onchange=()=>{selected.clear();if(checkAll.checked)rows.forEach(r=>selected.add(r.id));selection();};
  tbody.onchange=e=>{
    const id=e.target.closest('tr')?.dataset.key;
    if(!id)return;
    if(e.target.checked)selected.add(id);else selected.delete(id);
    selection();
  };
  box.addEventListener('click',e=>{
    if(e.target===dialog){dialog.close();return;}
    if(e.target.closest('input,label'))return;
    const b=e.target.closest('button');
    if(b?.hasAttribute('data-close')){dialog.close();return;}
    if(b?.hasAttribute('data-choice')){filter=+b.dataset.choice;refresh();return;}
    if(b?.hasAttribute('data-reset')){filter=0;search.value='';refresh();search.focus();return;}
    if(b?.dataset.sort){direction=field===b.dataset.sort?-direction:1;field=b.dataset.sort;refresh(false);return;}
    if(b===download){exportCsv(selected.size?rows.filter(r=>selected.has(r.id)):rows);return;}
    const id=b?.dataset.detail||e.target.closest('tr')?.dataset.key;
    if(!id)return;
    const r=records.find(item=>item.id===id);
    if(!r)return;
    if(!b)e.target.closest('tr').querySelector('[data-detail]').focus({preventScroll:true});
    $('[data-info]').innerHTML=`<h2 id="ac-title">${badge(r)}${r.name}</h2>
      <strong>${money(r.price)}</strong>
      <dl><dt>Order ID</dt><dd>${r.id}</dd><dt>For</dt><dd>${r.person}</dd><dt>Status</dt><dd>${status(r)}</dd><dt>Date</dt><dd>${r.date} IST</dd></dl>
      <p>${r.status===complete?(r.category==='fee'?'Included in money in.':'Included in money out.'):'Awaiting confirmation. Not counted in totals.'} Sample record only.</p>`;
    dialog.showModal();
  });
  animateTotals(box);
}
