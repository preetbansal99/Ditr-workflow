import {activityDetails} from './activity.js';
import {actions,bindTable,esc,tableView} from './common.js';
import {icon} from './icons.js';

const number = new Intl.NumberFormat('en-IN', {maximumFractionDigits:0});
const exact = new Intl.NumberFormat('en-IN', {minimumFractionDigits:2, maximumFractionDigits:2});
const money = value => '₹' + number.format(value);
const format = (value, style) => style === 'full' ? '₹' + exact.format(value) : style === 'money' ? money(value) : number.format(value);

function counter(value, style, delay, duration) {
  const finalText=format(value,style);
  return '<strong class="ov-count"><span class="sr">'+finalText+'</span><span aria-hidden="true" data-value="'+Number(value)+'" data-style="'+style+'" data-delay="'+delay+'" data-duration="'+duration+'">'+finalText+'</span></strong>';
}

function balance(p){
  const breakdown=[
    ['Outstanding','fees',p.due_paise,'Not yet paid'],
    ['Pending','inbox',p.pending_paise,'To review'],
    ['Paid out','activity',p.outgoing_paise,'Expenses']
  ];
  return `<section class="ov-panel ov-balance" aria-label="Fee summary">
    <div class="ov-line"><h2>Verified fees</h2><span class="ov-currency"><i aria-hidden="true"></i> INR</span></div>
    ${counter(p.verified_paise/100,'full',710,1630)}
    <span class="ov-trend">${esc(p.enrollments)} enrollments · bank-matched only</span>
    <div class="ov-actions"><a href="#fees">${icon('fees')}View fees</a><a href="/scan">${icon('search')}Scan receipt</a></div>
    <div class="ov-methods"><div>Ledger <span>All time</span></div>
      <div class="ov-tiles">${breakdown.map(([label,mark,value,caption],i)=>`
        <button type="button" data-balance="${i}">
          <span class="ov-method-label"><i>${icon(mark)}</i>${label}</span>
          ${counter(value/100,value%100?'full':'money',990+i*70,1170)}
          <span>${caption}</span>
        </button>`).join('')}</div>
    </div>
  </section>`;
}

function tiles(stats) {
  const keys=['leads','calendar','fees','fees'];
  return '<section class="ov-panel ov-stats" aria-label="Workspace metrics">'+stats.map(({label,value,note},i)=>`
    <a href="#${keys[i]}" class="ov-stat">
      <span class="ov-line"><span>${esc(label)}</span><i>${icon(keys[i])}</i></span>
      ${counter(value,'number',845+i*85,1350)}
      <span class="ov-trend">${esc(note)}</span>
    </a>`).join('')+'</section>';
}
function chart(series) {
  const peak=Math.max(1,...series.map(d=>d.meta+d.other));
  const step=Math.ceil(peak/5), count=Math.min(peak,5);
  return `<section class="ov-panel ov-history" aria-label="Lead intake">
    <h2>Lead intake</h2><p>Enquiries received over the last eight days · IST</p>
    <div class="ov-plot">
      <div class="ov-line"><h3>By source</h3><span class="ov-legend"><span>Meta</span><span>Other</span></span></div>
      <div class="ov-data">
        <div class="ov-scale" aria-hidden="true">${Array.from({length:count+1},(_,i)=>'<span>'+((count-i)*step)+'</span>').join('')}</div>
        ${series.map(({day,meta,other})=>`<button type="button" class="ov-bar" aria-pressed="false" aria-label="${esc(day)}: ${esc(meta)} Meta, ${esc(other)} other">
          <span class="ov-stack" aria-hidden="true"><i></i><i></i></span>
          <span class="ov-month">${esc(day.slice(8))}</span>
          <span class="ov-tip" aria-hidden="true"><b>${esc(day)}</b><span>Meta ${esc(meta)}</span><span>Other ${esc(other)}</span></span>
        </button>`).join('')}
      </div>
    </div>
  </section>`;
}

function campaignsPanel({primary:p,campaigns}){
  const unknown=p.reported_today_paise==null;
  const note=unknown?'No spend recorded yet':p.reported_today_paise>p.baseline_paise?'Over the reference amount':'Reported spend today';
  return `<div class="ov-side">
    <section class="ov-panel ov-budget">
      <h2>Today’s ad spend</h2>
      <div class="ov-track" aria-hidden="true"><i></i></div>
      <div class="ov-line"><strong>${esc(p.reported_today)}</strong><span>Daily baseline: <strong>${esc(p.baseline)}</strong></span></div>
      <div class="ov-legend"><span>${note}</span></div>
    </section>
    <section class="ov-panel ov-campaigns">
      <div class="ov-line"><h2><i>${icon('ads')}</i>Campaigns</h2><a href="#ads">View all</a></div>
      <div class="ov-deck" aria-label="Campaigns">
        ${campaigns.map(c=>`<a href="#ads" class="ov-pass">
          <span class="ov-pass-top">${icon('ads')}<b>${esc(c.day)}</b><i></i></span>
          <strong>${esc(c.campaign)}</strong>
          <span class="ov-pass-stats"><span>Spend<b>${esc(c.spend)}</b></span><span>Leads<b>${esc(c.leads)}</b></span><span>Enrolled<b>${esc(c.enrollments)}</b></span></span>
        </a>`).join('') || '<a class="ov-pass" href="/ads"><strong>No campaigns reported</strong><span>Record ad spend →</span></a>'}
      </div>
    </section>
  </div>`;
}

export function overview(data){
  return '<div class="ov"><div class="ov-layout">'+balance(data.primary)+tiles(data.stats)+chart(data.trend)+campaignsPanel(data)+
    '<div class="ov-recent">'+tableView(data,'Recent activity')+'</div></div></div>';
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

export function bindOverview(root,data,show) {
  const scope=root.querySelector('.ov');
  const table=scope.querySelector('.record-table');
  table.querySelector('.ov-footer').insertAdjacentHTML('beforeend','<a href="#activity">View all activity →</a>');
  bindTable(table,data,row=>activityDetails(show,data,row));
  const p=data.primary;
  const list=[
    ['Outstanding',p.due,'Pending receipts do not reduce the balance until verified.'],
    ['Pending review',p.pending,'Match each receipt against your own account first.'],
    ['Paid out',p.outgoing,'Recorded expenses are separate from Meta spend reports.']
  ];
  scope.querySelectorAll('[data-balance]').forEach((el,i)=>{
    const [title,amount,note]=list[i];
    el.onclick=()=>show(title,'<p><strong>'+esc(amount)+'</strong></p><p>'+note+'</p>'+actions(['#fees','View fees','fees'],['/ledger','Open ledger','activity']));
  });
  scope.querySelector('.ov-track i').style.width=(p.reported_today_paise==null?0:Math.min(100,p.reported_today_paise/p.baseline_paise*100))+'%';
  const peak=Math.max(1,...data.trend.map(d=>d.meta+d.other));
  const max=Math.ceil(peak/5)*Math.min(peak,5);
  scope.querySelectorAll('.ov-bar').forEach((b,i)=>{
    b.style.setProperty('--i',i);
    b.querySelectorAll('i').forEach((part,j)=>{
      part.style.height=data.trend[i][j?'other':'meta']/max*100+'%';
    });
  });
  scope.querySelectorAll('.ov-stat').forEach((el,i)=>el.style.setProperty('--i',i));
  playNumbers(scope);
  const closeTips=()=>scope.querySelectorAll('.ov-bar[aria-pressed="true"]').forEach(b=>b.setAttribute('aria-pressed','false'));
  scope.querySelectorAll('.ov-bar').forEach(bar=>{
    bar.onclick=()=>{const pressed=bar.getAttribute('aria-pressed')==='true';closeTips();bar.setAttribute('aria-pressed',String(!pressed));};
    bar.onblur=closeTips;
    bar.onkeydown=e=>{if(e.key==='Escape'){closeTips();bar.blur();}};
  });

}
