import {icon} from './icons.js';

// Server rows and draft text are untrusted; all dynamic HTML passes through esc.
export const esc = x => String(x ?? '').replace(/[&<>"']/g, ch => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
})[ch]);
export const initials = x => esc(String(x).trim().split(/\s+/).slice(0,2).map(s => Array.from(s)[0]).join('').toUpperCase());
export const find = (row,q) => !q || Object.values(row).join(' ').toLowerCase().includes(q.toLowerCase().trim());
export const fields = (columns,row) => '<dl class="record-fields">'+columns.map(c=>
  '<dt>'+esc(c.label)+'</dt><dd>'+esc(row[c.key] === '' ? 'Not set' : row[c.key] ?? 'Not reported')+'</dd>').join('')+'</dl>';
export const statusClass = text => /rejected|overdue|blocked|opted out|closed/i.test(text) ? 'ov-pending' :
  /paid|verified|approved|allowed|completed|enrolled/i.test(text) ? 'ov-done' : 'ov-progress';

export function metrics(stats, icons=[]) {
  return '<div class="dl-metrics">'+stats.map(({label,value,note},i)=>
    '<div class="dl-metric"><div><span>'+icon(icons[i] || 'activity')+'</span>'+esc(label)+'</div>'+
    '<strong>'+esc(value ?? 'Not reported')+'</strong><small>'+esc(note)+'</small></div>').join('')+'</div>';
}

export function actions(...links) {
  // Trusted internal routes only, never data from the server.
  return '<div class="action-row">'+links.map(([url,label,mark])=>
    '<a class="action" href="'+url+'">'+(mark?icon(mark):'')+label+'</a>').join('')+'</div>';
}

export function tableView({columns,rows}, label, filterKey='status') {
  const values = [...new Set(rows.map(row=>row[filterKey]).filter(Boolean))];
  const filterLabel = columns.find(c=>c.key===filterKey)?.label || 'status';
  return `<section class="ov-panel record-table">
    <div class="ov-toolbar"><h2>${esc(label)}</h2>
      <label class="ov-search">${icon('search')}<input type="search" placeholder="Search" aria-label="Search ${esc(label)}" autocomplete="off"></label>
      ${values.length ? `<label class="ov-filter"><span>All ${esc(filterLabel.toLowerCase())}</span>
        <svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.7"><path d="M3 6h18M7 12h13M12 18h7"/></svg>
        <select aria-label="Filter by ${esc(filterLabel)}" data-filter="${esc(filterKey)}"><option value="">All ${esc(filterLabel.toLowerCase())}</option>
        ${values.map(x=>'<option>'+esc(x)+'</option>').join('')}</select></label>` : ''}
    </div>
    <div class="ov-scroll" role="region" aria-label="${esc(label)}" tabindex="0">
      <table><thead><tr>${columns.map(c=>'<th scope="col" aria-sort="none"><button type="button" data-sort="'+esc(c.key)+'">'+esc(c.label)+'</button></th>').join('')}<th><span class="sr">Details</span></th></tr></thead>
      <tbody></tbody></table>
    </div>
    <div class="ov-line ov-footer"><span role="status"></span></div>
  </section>`;
}

const collator = new Intl.Collator('en-IN',{numeric:true,sensitivity:'base'});
const sortKey = v => String(v).replace(/[₹,]/g,'');
function compare(a,b) {
  const x=sortKey(a), y=sortKey(b);
  return x && y && Number.isFinite(+x) && Number.isFinite(+y) ? Number(x)-Number(y) : collator.compare(x,y);
}
export function bindTable(scope, {columns,rows}, showDetails) {
  const search=scope.querySelector('input'), select=scope.querySelector('select'), body=scope.querySelector('tbody');
  let key='', direction=1;
  function paint(){
    const indexes=rows.map((_,i)=>i).filter(i=>find(rows[i],search.value) && (!select?.value || rows[i][select.dataset.filter]===select.value));
    if (select) scope.querySelector('.ov-filter span').textContent=select.selectedOptions[0].textContent;
    if (key) indexes.sort((a,b)=>direction*compare(rows[a][key], rows[b][key]));
    body.innerHTML=indexes.map(i=>'<tr data-record="'+i+'">'+columns.map(({key:k})=>{
      const raw=rows[i][k], val=esc(raw ?? 'Not reported') || '—';
      return '<td>'+(k==='status'?'<span class="ov-state '+statusClass(raw)+'">'+val+'</span>':val)+'</td>';
    }).join('')+'<td><button type="button" aria-label="View record '+(i+1)+'">•••</button></td></tr>').join('') ||
      '<tr><td class="ov-empty" colspan="'+(columns.length+1)+'">'+(rows.length?'No match. Try a different search or filter.':'No records yet.')+'</td></tr>';
    scope.querySelector('[role=status]').textContent=indexes.length+' of '+rows.length+' records';
  }
  scope.querySelectorAll('[data-sort]').forEach(button=>button.onclick=()=>{
    direction=key===button.dataset.sort?-direction:1;
    key=button.dataset.sort;
    scope.querySelectorAll('[aria-sort]').forEach(th=>th.setAttribute('aria-sort','none'));
    button.closest('th').setAttribute('aria-sort',direction>0?'ascending':'descending');
    paint();
  });
  body.onclick = event=>{
    const row=event.target.closest('[data-record]');
    if(row) showDetails(rows[+row.dataset.record]);
  };
  search.oninput=paint;
  if (select) select.onchange=paint;
  paint();
}

// No browser-side credentials or preloaded personal data. The owner cookie is
// HttpOnly; a fresh session CSRF token is read immediately before each change.
export async function getJSON(path, init={}) {
  const response=await fetch(path,{credentials:'same-origin',mode:'same-origin',cache:'no-store',...init});
  if (response.status===401 || (response.redirected && new URL(response.url).pathname==='/login')) {
    throw new Error('signed-out');
  }
  if (response.status===400 && response.headers.get('content-type')?.includes('application/json')) {
    const detail=await response.json();
    const problem=new Error('validation');
    if(typeof detail.error==='string')problem.reason=detail.error;
    throw problem;
  }
  if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('request-'+response.status);
  }
  return response.json();
}
export async function token(){
  const {csrf}=await getJSON('/api/session');
  if (!csrf || typeof csrf!=='string') throw new Error('signed-out');
  return csrf;
}
export async function postAction(path,payload) {
  return getJSON(path,{
    method:'POST',
    headers:{'Content-Type':'application/json','X-CSRF-Token':await token()},
    body:JSON.stringify(payload)
  });
}

export function reportError(status,error) {
  if(error.message==='signed-out'){
    status.innerHTML='<a class="action" href="/login">Sign in again</a>';
    return;
  }
  status.textContent=error.reason || 'Could not confirm the change. Check your connection and reload before retrying.';
}
