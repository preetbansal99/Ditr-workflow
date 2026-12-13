// DITR demo fixtures only. Selecting or filtering a fee cannot change any payment.
const students = [
  ['Diya Sethi', 18, 'Pending'],
  ['Nikhil Verma', 16, 'Pending'],
  ['Tanya Roy', 5, 'Overdue'],
  ['Anaya Rao', 13, 'Paid', 'UPI'],
  ['Siddharth Bose', 4, 'Overdue'],
  ['Rohan Patel', 12, 'Paid', 'UPI'],
  ['Sana Khan', 11, 'Paid', 'UPI'],
  ['Aarav Shah', 10, 'Paid', 'UPI'],
  ['Ishita Jain', 9, 'Paid', 'Bank'],
  ['Kabir Arora', 8, 'Paid', 'Bank'],
  ['Meera Iyer', 7, 'Paid', 'Bank'],
  ['Dev Kapoor', 6, 'Paid', 'Cash'],
];
const entries = students.map(([name, day, status, mode], index) => ({
  name, day, status, mode, id: 'FEE-2026-0' + (46 - index), amount: 6000,
  course: index % 2 ? 'Course B' : 'Course A', shade: index % 6
}));
export const paidFees = entries.filter(entry => entry.status === 'Paid');
const currency = new Intl.NumberFormat('en-IN', { style:'currency', currency:'INR' });
const sum = records => currency.format(records.reduce((s,r) => s+r.amount,0));
const forStatus = status => entries.filter(entry => status === 'All' || entry.status === status);
const date = item => item.day + ' Dec 2026';
const icon = path => `<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`;
const glyphs = {
  Pending: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',
  Paid: 'M5 12l5 5 9-10',
  Overdue: 'M12 3L2 21h20L12 3zM12 10v4m0 3v.1',
  Download: 'M12 3v12M7 10l5 5 5-5M4 16v4h16v-4',
  Draft: 'M4 20l4-1L21 6l-3-3L5 16l-1 4zM15 6l3 3'
};
function summary(title, tone, rows, caption) {
  return `<section class="fee-stat" data-tone="${tone}">
    <h2><span>${icon(glyphs[tone])}</span>${title}</h2>
    <strong>${sum(rows)}</strong><small>${caption}</small>
  </section>`;
}
function filter(status) {
  return `<button type="button" data-fee-filter="${status}" aria-pressed="${status==='All'}">${status}<span>${forStatus(status).length}</span></button>`;
}
function row(item, selected) {
  const initials = item.name.split(' ').map(word => word[0]).join('');
  const action = item.mode ? 'paid' : 'due';
  return `<button type="button" class="fee-row" data-fee-id="${item.id}" aria-pressed="${item === selected}" aria-controls="fee-detail">
    <span class="fee-avatar fee-shade-${item.shade}" aria-hidden="true">${initials}</span>
    <span class="fee-info"><strong>${item.name}</strong><small>${item.id} · ${action} ${date(item)}</small></span>
    <span class="fee-price">${currency.format(item.amount)}</span>
    <span class="fee-tag" data-tone="${item.status}">${item.status}</span>
  </button>`;
}
function detail(item) {
  const paid = item.status === 'Paid', amount = currency.format(item.amount);
  return `<article class="fee-paper" aria-labelledby="fee-person">
    <header>
      <span class="logo" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
      <div><strong>DITR</strong><small>Student fees</small></div>
      <div><strong>${item.id}</strong><small>Sample ${paid?'receipt':'statement'}</small></div>
    </header>
    <div class="fee-bill">
      <div><small>Billed to</small><h2 id="fee-person">${item.name}</h2><small>${item.course}</small></div>
      <div><small>${paid?'Paid on':'Due on'}</small><strong>${date(item)}</strong>${paid?`<small>${item.mode}</small>`:''}</div>
    </div>
    <table>
      <thead><tr><th scope="col">Item</th><th scope="col">Amount</th></tr></thead>
      <tbody><tr><td>Enrollment fee</td><td>${amount}</td></tr></tbody>
      <tfoot><tr><th scope="row">${paid?'Total paid':'Total due'}</th><td>${amount}</td></tr></tfoot>
    </table>
    <div class="fee-receipt-status" data-tone="${item.status}">${item.status}</div>
    <div class="fee-actions">
      ${paid?'':`<button type="button" data-fee-draft aria-expanded="false" aria-controls="fee-draft">${icon(glyphs.Draft)}Draft reminder</button>`}
      <button type="button" data-fee-download>${icon(glyphs.Download)}Download</button>
      <button type="button" class="fee-back" data-fee-back>Back to list</button>
    </div>
    ${paid?'':`<div id="fee-draft" hidden><strong>Draft only · not sent</strong>
      <p>Hi ${item.name.split(' ')[0]}, a reminder that your ${item.course} enrollment fee of ${amount} ${item.status==='Overdue'?'was':'is'} due on ${date(item)}. If you’ve already paid, please disregard this message. Thank you!</p></div>`}
  </article>`;
}
export function fees() {
  const unpaid = entries.filter(item => !item.mode);
  const overdue = forStatus('Overdue');
  return `<div class="fees-view">
    <div class="fee-stats">
      ${summary('Outstanding', 'Pending', unpaid, unpaid.length + ' unpaid fees')}
      ${summary('Paid', 'Paid', paidFees, paidFees.length + ' receipts in December')}
      ${summary('Overdue', 'Overdue', overdue, overdue.length + ' of ' + unpaid.length + ' outstanding')}
    </div>
    <div class="fee-grid">
      <section class="fee-register" aria-label="Student fees">
        <div class="fee-filters" role="group" aria-label="Fee status">${['All','Paid','Pending','Overdue'].map(filter).join('')}</div>
        <div class="fee-rows">${entries.map(item => row(item,entries[0])).join('')}</div>
      </section>
      <div id="fee-detail" tabindex="-1">${detail(entries[0])}</div>
    </div>
    <span class="sr" role="status" data-fee-note></span>
  </div>`;
}
function download(item) {
  const text = [
    'DITR · FICTIONAL SAMPLE · NOT PROOF OF PAYMENT', '',
    item.id, item.name, item.course, 'Enrollment fee: ' + currency.format(item.amount),
    'Status: ' + item.status, (item.mode ? 'Paid on: ' : 'Due on: ') + date(item),
    item.mode ? 'Method: ' + item.mode : 'No payment recorded.', '',
    'Demo only. No payment is requested or processed.'
  ].join('\n');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([text], { type:'text/plain;charset=utf-8' }));
  link.download = 'DITR-sample-' + item.id + '.txt';
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 3000);
}
export function bindFees(root) {
  const view = root.querySelector('.fees-view');
  const rows = view.querySelector('.fee-rows');
  const paper = view.querySelector('#fee-detail');
  const note = view.querySelector('[data-fee-note]');
  let selected = entries[0];
  const narrow = () => matchMedia('(max-width: 960px)').matches;
  function choose(item) {
    selected = item;
    rows.querySelectorAll('[data-fee-id]').forEach(button => button.setAttribute('aria-pressed',String(button.dataset.feeId === item.id)));
    paper.innerHTML = detail(item);
    note.textContent = item.name + ', ' + item.status + '. ' + currency.format(item.amount);
  }
  view.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    const status = button.dataset.feeFilter;
    if (status) {
      if (button.getAttribute('aria-pressed') === 'true') return;
      view.querySelectorAll('[data-fee-filter]').forEach(other => other.setAttribute('aria-pressed', String(other===button)));
      const records = forStatus(status);
      const next = records.includes(selected) ? selected : records[0];
      rows.innerHTML = records.map(item => row(item, next)).join('');
      rows.scrollTop = 0;
      choose(next);
      const active = rows.querySelector('[aria-pressed="true"]');
      if (active.getBoundingClientRect().bottom > rows.getBoundingClientRect().bottom) {
        rows.scrollTop += active.getBoundingClientRect().bottom - rows.getBoundingClientRect().bottom;
      }
      note.textContent = records.length + ' fees. ' + note.textContent;
    } else if (button.dataset.feeId) {
      choose(entries.find(item => item.id === button.dataset.feeId));
      if (narrow()) {
        paper.focus({preventScroll:true});
        paper.scrollIntoView({block:'nearest'});
      }
    } else if (button.hasAttribute('data-fee-back')) {
      rows.querySelector('[aria-pressed="true"]').focus();
    } else if (button.hasAttribute('data-fee-draft')) {
      const draft = paper.querySelector('#fee-draft');
      draft.hidden = !draft.hidden;
      button.setAttribute('aria-expanded',String(!draft.hidden));
      if (!draft.hidden) draft.scrollIntoView({block:'nearest'});
    } else if (button.hasAttribute('data-fee-download')) {
      download(selected);
      note.textContent = 'Download requested for sample ' + selected.id;
    }
  });
}
