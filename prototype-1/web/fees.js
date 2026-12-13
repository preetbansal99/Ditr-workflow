import {actions,bindTable,esc,fields,find,initials,metrics,tableView} from './common.js';

const tone=status=>status==='Paid'?'Paid':status==='Credit'?'Pending':'Overdue';
const expenses=data=>({rows:data.expenses,columns:[
  {key:'paid_on',label:'Paid on'},{key:'payee',label:'Payee'},{key:'category',label:'Category'},{key:'amount',label:'Amount'}
]});
function statement(row,receipts){
  const related=receipts.filter(r=>r.enrollment_id===row.id);
  const lines=[['Agreed fee',row.fee],['Verified payments',row.verified],['Pending review · not credited',row.pending]];
  if(row.status==='Credit')lines.push(['Credit',row.credit]);
  return `<article class="fee-paper" aria-labelledby="fee-person">
    <header>
      <span class="logo" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
      <div><strong>DITR</strong><small>Student fees</small></div>
      <div><strong>#${esc(row.id)}</strong><small>Enrollment statement</small></div>
    </header>
    <div class="fee-bill">
      <div><small>Student #${esc(row.student_id)}</small><h2 id="fee-person">${esc(row.name)}</h2><small>${esc(row.course)}</small></div>
      <div><small>Balance</small><strong>${esc(row.status)}</strong></div>
    </div>
    <table>
      <thead><tr><th scope="col">Item</th><th scope="col">Amount</th></tr></thead>
      <tbody>${lines.map(([label,value])=>'<tr><td>'+label+'</td><td>'+esc(value)+'</td></tr>').join('')}</tbody>
      <tfoot><tr><th scope="row">Outstanding</th><td>${esc(row.due)}</td></tr></tfoot>
    </table>
    <div class="fee-receipt-status" data-tone="${tone(row.status)}">Receipt history</div>
    ${related.map(r=>`<p class="receipt-line"><span>#${esc(r.id)} · ${esc(r.paid_at)}<small>${esc(r.status)}</small></span><strong>${esc(r.amount)}</strong></p>`).join('')||'<small>No receipts recorded yet.</small>'}
    <div class="fee-actions"><a class="action" href="/ledger">Open ledger</a><button type="button" data-fee-back class="fee-back">Back to list</button></div>
  </article>`;
}
export function fees(data){
  return metrics(data.stats,['fees','activity','calendar','fees'])+
    actions(['/ledger','Students & payments','fees'],['/scan','Scan receipt','search'])+
    `<div class="fees-view"><div class="fee-grid">
      <section class="fee-register" aria-label="Student balances">
        <div class="fee-filters" role="group" aria-label="Balance status">${['All','Paid','Due','Credit'].map(s=>
          '<button type="button" data-fee-filter="'+s+'" aria-pressed="'+(s==='All')+'">'+s+'<span>'+data.rows.filter(r=>s==='All'||s===r.status).length+'</span></button>').join('')}</div>
        <input class="record-search" type="search" autocomplete="off" aria-label="Search students and courses" placeholder="Search students and courses">
        <div class="fee-rows"></div>
      </section>
      <div id="fee-detail" tabindex="-1"></div>
    </div></div><div class="ov tables">${tableView(expenses(data),'Outgoing payments','category')}</div>`;
}
export function bindFees(root,data,show){
  const list=root.querySelector('.fee-rows'), detail=root.querySelector('#fee-detail'), search=root.querySelector('.record-search');
  let status='All', selected;
  function open(row,focus=false){
    selected=row;
    list.querySelectorAll('[data-fee-id]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.feeId===row.id)));
    detail.innerHTML=statement(row,data.receipts);
    detail.querySelector('[data-fee-back]').onclick=()=>list.querySelector('[aria-pressed=true]')?.focus();
    if(focus&&matchMedia('(max-width:960px)').matches)detail.focus();
  }
  function paint(){
    const rows=data.rows.filter(r=>(status==='All'||r.status===status)&&find(r,search.value));
    list.innerHTML=rows.map((r,i)=>`<button type="button" class="fee-row" data-fee-id="${esc(r.id)}" aria-controls="fee-detail">
      <span class="fee-avatar fee-shade-${i%6}" aria-hidden="true">${initials(r.name)}</span>
      <span class="fee-info"><strong>${esc(r.name)}</strong><small>#${esc(r.id)} · ${esc(r.course)}</small></span>
      <span class="fee-price">${esc(r.status==='Paid'?r.verified:r.status==='Credit'?r.credit:r.due)}</span>
      <span class="fee-tag" data-tone="${tone(r.status)}">${esc(r.status)}</span></button>`).join('')||'<p>No matching enrollments.</p>';
    if(rows.length)open(rows.includes(selected)?selected:rows[0]);
    else detail.textContent='No enrollment selected.';
  }
  list.onclick=e=>{
    const b=e.target.closest('[data-fee-id]');
    if(b)open(data.rows.find(r=>r.id===+b.dataset.feeId),true);
  };
  root.querySelectorAll('[data-fee-filter]').forEach(btn=>btn.onclick=()=>{
    root.querySelectorAll('[data-fee-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
    status=btn.dataset.feeFilter;
    paint();
  });
  search.oninput=paint;
  paint();
  const out=expenses(data);
  bindTable(root.querySelector('.record-table'),out,r=>show(r.payee,fields(out.columns,r)+actions(['/ledger','Open ledger','fees'])));
}
