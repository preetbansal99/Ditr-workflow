import { records } from './activity.js';
import { icon } from './icons.js';

// All figures are fictional. The December breakdown is shared with the Fees and Ads samples.
const methods = [
  ['UPI', 'phone', 24000, 4],
  ['Bank', 'bank', 18000, 3],
  ['Cash', 'cash', 6000, 1]
];
const campaigns = [
  ['Course enquiries', 2540, 16, 5],
  ['December admissions', 1280, 8, 3]
];
const received = methods.reduce((sum, m) => sum + m[2], 0);
const spent = campaigns.reduce((sum, c) => sum + c[1], 0);
const baseline = 6000;
const metrics = [
  ['Meta leads', 'leads', 24, false, 20, 'leads'],
  ['Ad spend', 'ads', spent, true, -5, 'ads'],
  ['Meta enrollments', 'hat', 8, false, 14, 'fees'],
  ['Net receipts', 'wallet', received - 12000, true, 13, 'activity']
];
// Values in INR: month, expenses, net receipts.
const series = [
  ['May', 19800, 15100], ['Jun', 14500, 26100], ['Jul', 10750, 22600],
  ['Aug', 17900, 19500], ['Sep', 14400, 27400], ['Oct', 25300, 21800],
  ['Nov', 12630, 31820], ['Dec', 12000, received - 12000]
];
const shapes = {
  phone:'<rect x="6" y="2.5" width="12" height="19" rx="3"/><path d="M10 18h4"/>',
  bank:'<path d="M2 8L12 3l10 5v2H2zM3 21h18M5 17h14M6 10v7m6-7v7m6-7v7"/>',
  cash:'<rect x="2" y="5" width="20" height="14" rx="3"/><circle cx="12" cy="12" r="3"/><path d="M5 12h.3m13.4 0h.3"/>',
  hat:'<path d="M2 9l10-5 10 5-10 5zM6 12v5q6 4 12 0v-5M22 9v8"/>',
  wallet:'<rect x="3" y="5" width="18" height="15" rx="3"/><path d="M3 10h18M16 15h2"/>',
  more:'<path stroke-width="3" d="M4 12h.1M12 12h.1M20 12h.1"/>',
  filter:'<path d="M3 6h18M7 12h13M12 18h7"/>',
  antenna:'<path d="M5 10q2 2 0 4M9 7q5 5 0 10m4-13q8 8 0 16"/>',
  up:'<path d="M12 20V4M5 11l7-7 7 7"/>',
  down:'<path d="M12 4v16M5 13l7 7 7-7"/>',
  calendar:'<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10h18M7 3v4m10-4v4"/>'
};
function glyph(name) {
  return shapes[name] ? '<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' + shapes[name] + '</svg>' : icon(name);
}
const number = new Intl.NumberFormat('en-IN', {maximumFractionDigits:0});
const exact = new Intl.NumberFormat('en-IN', {minimumFractionDigits:2, maximumFractionDigits:2});
const money = value => '₹' + number.format(value);
const format = (value, style) => style === 'full' ? '₹' + exact.format(value) : style === 'money' ? money(value) : number.format(value);
const escape = s => String(s).replace(/[&<>"']/g, ch => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[ch]));
function counter(value, style, delay, duration) {
  return '<strong class="ov-count" aria-label="' + format(value, style) + '"><span aria-hidden="true" data-value="' + value + '" data-style="' + style + '" data-delay="' + delay + '" data-duration="' + duration + '">' + format(value, style) + '</span></strong>';
}
function trend(delta, label='This month') {
  const direction = delta<0 ? 'down':'up';
  return '<span class="ov-trend"><span class="ov-chip ov-' + direction + '"><span class="sr">' + direction + '</span>' + glyph(direction) + Math.abs(delta) + '%</span>' + label + '</span>';
}
function balance() {
  return `<section class="ov-panel ov-balance" aria-label="Fee summary">
    <div class="ov-line"><h2>Verified fees</h2><span class="ov-currency"><i aria-hidden="true"></i> INR</span></div>
    ${counter(received,'full',710,1630)}${trend(8,'since last month')}
    <div class="ov-actions"><a href="#fees">${glyph('fees')}View fees</a><a href="#leads">${glyph('leads')}View leads</a></div>
    <div class="ov-methods"><div>Receipts <span>8 verified</span></div>
      <div class="ov-tiles">${methods.map(([method, mark, value, count], idx) => `
        <button type="button" data-method="${idx}" aria-label="${method}, ${money(value)}, ${count} ${count===1?'receipt':'receipts'}. Show details">
          <span class="ov-method-label"><i>${glyph(mark)}</i>${method}</span>
          ${counter(value,'money',990 + idx*70,1170)}
          <span>${count} ${count===1?'receipt':'receipts'}</span><span class="ov-ok">Verified</span>
        </button>`).join('')}</div>
    </div>
  </section>`;
}
function tiles() {
  return '<section class="ov-panel ov-stats" aria-label="December metrics">' + metrics.map(([label, mark, value, currency, change, target], i)=>`
    <a href="#${target}" class="ov-stat" style="--i:${i}">
      <span class="ov-line"><span>${label}</span><i>${glyph(mark)}</i></span>
      ${counter(value,currency ? 'money':'number',845+i*85,1350)}
      ${trend(change)}
    </a>`).join('') + '</section>';
}
function chart() {
  return `<section class="ov-panel ov-history" aria-label="Monthly fee collections">
    <h2>Fee collections</h2><p>Verified fees from May to December 2026</p>
    <div class="ov-plot">
      <div class="ov-line"><h3>Monthly split</h3><span class="ov-legend"><span>Net</span><span>Expenses</span></span></div>
      <div class="ov-data">
        <div class="ov-scale" aria-hidden="true">${['50k','40k','30k','20k','10k','0'].map(label=>'<span>'+label+'</span>').join('')}</div>
        ${series.map(([month, expense, net], i)=>`<button type="button" class="ov-bar" aria-pressed="false" aria-label="${month}: ${money(net+expense)} verified, ${money(expense)} expenses, ${money(net)} net" style="--i:${i}">
          <span class="ov-stack" aria-hidden="true"><i style="height:${net / 500}%"></i><i style="height:${expense / 500}%"></i></span>
          <span class="ov-month">${month}</span>
          <span class="ov-tip" aria-hidden="true"><b>${month} · ${money(net + expense)}</b><span>Net ${money(net)}</span><span>Expenses ${money(expense)}</span></span>
        </button>`).join('')}
      </div>
    </div>
  </section>`;
}
function campaignsPanel(){
  return `<div class="ov-side">
    <section class="ov-panel ov-budget">
      <h2>Monthly ad budget</h2>
      <div class="ov-track" role="img" aria-label="${money(spent)} spent of ${money(baseline)} sample budget">${campaigns.map(c=>'<i style="width:'+100*c[1]/baseline+'%"></i>').join('')}</div>
      <div class="ov-line"><span><strong>${money(spent)}</strong> spent out of</span><strong>${money(baseline)}</strong></div>
      <div class="ov-legend"><span>Course enquiries</span><span>Admissions</span></div>
    </section>
    <section class="ov-panel ov-campaigns">
      <div class="ov-line"><h2><i>${glyph('ads')}</i>Campaigns</h2><a href="#ads">View all</a></div>
      <div class="ov-deck" aria-label="Campaigns">
        ${campaigns.map(([name, value, leads, enrolled])=>`<a href="#ads" class="ov-pass" aria-label="${name}, ${money(value)} spend, ${leads} leads, ${enrolled} enrolled">
          <span class="ov-pass-top">${glyph('antenna')}<b>Sample</b><i></i></span>
          <strong>${name}</strong>
          <span class="ov-pass-stats"><span>Spend<b>${money(value)}</b></span><span>Leads<b>${leads}</b></span><span>Enrolled<b>${enrolled}</b></span></span>
        </a>`).join('')}
      </div>
    </section>
  </div>`;
}
function activity() {
  return `<section class="ov-panel ov-recent" aria-label="Recent activities">
    <div class="ov-toolbar"><h2><a href="#activity">Recent activities</a></h2>
      <label class="ov-search">${glyph('search')}<input type="search" aria-label="Search recent activities" placeholder="Search"></label>
      <label class="ov-filter"><span>Filter</span>${glyph('filter')}<select aria-label="Filter activities by status">
        <option value="">All statuses</option><option>Completed</option><option>Pending</option><option>In Progress</option>
      </select></label>
    </div>
    <div class="ov-scroll">
      <table><thead><tr><th><input type="checkbox" aria-label="Select all visible activities"></th><th>Record ID</th><th>Activity</th><th>Amount</th><th>Status</th><th>Date</th><th><span class="sr">Details</span></th></tr></thead><tbody></tbody></table>
    </div>
    <div class="ov-line ov-footer"><span role="status"></span><a href="#activity">View all activity</a></div>
  </section>`;
}
function activityRow(rec, i, checked){
  const mark = {fee:'wallet',expense:'cash',ad:'ads',refund:'wallet',enroll:'hat'}[rec.category] || 'activity';
  const status = rec.status === 'Completed' ? 'done' : rec.status==='Pending' ? 'pending' : 'progress';
  return `<tr data-record="${i}">
    <td><input type="checkbox" aria-label="Select ${escape(rec.id)}" ${checked?'checked':''}></td>
    <td>${escape(rec.id)}</td><td><span class="ov-event"><i data-mark="${mark}">${glyph(mark)}</i>${escape(rec.name)}</span></td>
    <td>${money(rec.price)}</td>
    <td><span class="ov-state ov-${status}">${escape(rec.status)}</span></td><td>${escape(rec.date)}</td>
    <td><button type="button" aria-label="Details for ${escape(rec.id)}">${glyph('more')}</button></td>
  </tr>`;
}
export function overview(){
  return '<div class="ov"><div class="ov-layout">' + balance()+tiles()+chart()+campaignsPanel()+activity() +
    '</div><dialog class="ov-dialog" aria-labelledby="ov-detail-title"><form method="dialog"><div class="ov-line"><h2 id="ov-detail-title"></h2><button aria-label="Close details">×</button></div><dl></dl><a></a></form></dialog></div>';
}
function playNumbers(scope) {
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const disabled=()=>reduced.matches || document.documentElement.dataset.motion==='off';
  if (disabled()) return;
  const items = [...scope.querySelectorAll('.ov-count [data-value]')].map(node=>({
    node, value:+node.dataset.value, style:node.dataset.style, delay:+node.dataset.delay,
    duration:+node.dataset.duration, last:''
  }));
  const start=performance.now();
  // Stagger and quartic ease-out fitted to the reference at 10.45–12.22s.
  function tick(now) {
    if(!scope.isConnected) return;
    let moving=false;
    const skip=disabled();
    for (const item of items) {
      const t = skip ? 1 : Math.max(0,Math.min(1,(now-start-item.delay)/item.duration));
      const text=format(item.value*(1-Math.pow(1-t,4)),item.style);
      if (item.last !== text) item.node.textContent = item.last = text;
      if(t<1) moving=true;
    }
    if (moving) requestAnimationFrame(tick);
  }
  tick(start);
}
export function mountOverview(root) {
  const scope=root.querySelector('.ov');
  if(!scope) return;
  playNumbers(scope);
  const find = s=>scope.querySelector(s);
  const detail=find('.ov-dialog');
  function openDetails(title, fields, url, label) {
    find('#ov-detail-title').textContent=title;
    find('.ov-dialog dl').innerHTML = fields.map(([key,val])=>'<dt>'+escape(key)+'</dt><dd>'+escape(val)+'</dd>').join('');
    const link=find('.ov-dialog a');
    link.href=url; link.textContent=label;
    detail.showModal();
  }
  detail.onclick=e=>{if(e.target===detail||e.target.closest('a'))detail.close();};
  scope.querySelectorAll('[data-method]').forEach(button=>button.onclick=()=>{
    const [name,,value,count]=methods[+button.dataset.method];
    openDetails(name+' receipts',[['Month','December 2026'],['Verified total',money(value)],['Receipt count',count],['Source','Sample records']],'#fees','Open fees');
  });
  const closeTips=()=>scope.querySelectorAll('.ov-bar[aria-pressed="true"]').forEach(b=>b.setAttribute('aria-pressed','false'));
  scope.querySelectorAll('.ov-bar').forEach(bar=>{
    bar.onclick=()=>{const pressed=bar.getAttribute('aria-pressed')==='true';closeTips();bar.setAttribute('aria-pressed',String(!pressed));};
    bar.onblur=closeTips;
    bar.onkeydown=e=>{if(e.key==='Escape'){closeTips();bar.blur();}};
  });
  const search=find('.ov-search input'), filter=find('.ov-filter select'), all=find('thead input');
  const tbody=find('tbody'), message=find('.ov-footer span');
  const selected=new Set();
  let visible=[];
  function syncChecks(){
    const n=visible.filter(i=>selected.has(i)).length;
    all.disabled=!visible.length;
    all.indeterminate=n>0 && n<visible.length;
    all.checked=!!visible.length && n===visible.length;
    message.textContent=selected.size ? selected.size+' selected' : visible.length+' of '+records.length+' records';
    tbody.querySelectorAll('tr[data-record]').forEach(row=>{row.querySelector('input').checked=selected.has(+row.dataset.record);});
  }
  function paint(){
    const q=search.value.toLowerCase().trim();
    find('.ov-filter span').textContent=filter.value || 'Filter';
    visible = records.map((_,i)=>i).filter(i=>{
      const r=records[i];
      return (!filter.value || filter.value===r.status) && [r.id,r.name,r.status,r.date,r.person,r.price,money(r.price)].join(' ').toLowerCase().includes(q);
    }).slice(0,5);
    tbody.innerHTML = visible.map(i=>activityRow(records[i],i,selected.has(i))).join('') || '<tr><td colspan="7" class="ov-empty">No matching activity. Change the search or filter.</td></tr>';
    syncChecks();
  }
  all.onchange=()=>{for(const i of visible) {if(all.checked)selected.add(i);else selected.delete(i);}syncChecks();};
  tbody.onchange=e=>{
    if(!e.target.matches('input')) return;
    const i=+e.target.closest('tr').dataset.record;
    if(e.target.checked) selected.add(i); else selected.delete(i);
    syncChecks();
  };
  tbody.onclick=e=>{
    const row=e.target.closest('tr[data-record]');
    if (!row || e.target.closest('input')) return;
    const r=records[+row.dataset.record];
    openDetails(r.name,[['Record',r.id],['Name',r.person||'DITR'],['Amount',money(r.price)],['Status',r.status],['Date',r.date]],'#activity','Open activity');
  };
  search.oninput=filter.onchange=()=>{selected.clear();paint();};
  paint();
}
