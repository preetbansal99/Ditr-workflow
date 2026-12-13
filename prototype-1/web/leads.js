import {actions,esc,fields,find,initials,metrics,postAction,reportError} from './common.js';
import {icon} from './icons.js';

const stages=['New','Contacted','Qualified','Enrolled','Closed'];
const active=r=>r.status!=='Enrolled' && r.permission!=='Opted out';
const options=r=>stages.filter(s=>s!=='Enrolled'&&(s!=='Contacted'||r.permission==='Allowed'));

function editLead(lead,columns,show,suggested){
  const allowed=lead.permission==='Allowed';
  const form=active(lead)?`<form class="lead-editor">
    <label>Stage<select name="status">${options(lead).map(stage=>'<option value="'+stage.toLowerCase()+'" '+((suggested||lead.status)===stage?'selected':'')+'>'+stage+'</option>').join('')}</select></label>
    ${allowed?`<label>Follow-up date<input type="date" min="${esc(lead.received_on)}" name="followup" value="${esc(lead.followup)}"></label>`:'<p>Confirm permission in the lead inbox to schedule contact.</p>'}
    <p data-clear hidden>Closing a lead clears the follow-up date.</p>
    <button type="submit" class="action">Save changes</button><div role="status"></div>
  </form>`:'<p>'+(lead.status==='Enrolled'?'View this student in the fee register.':'Contact blocked. This person opted out.')+'</p>';
  const body=show(lead.name,fields(columns,lead)+form+actions(['/leads','Lead inbox','leads'],['/ledger','Enrollments','fees']));
  const editor=body.querySelector('.lead-editor');
  if(!editor)return;
  const {status,followup}=editor.elements;
  function sync(){
    if(followup)followup.disabled=status.value==='closed';
    editor.querySelector('[data-clear]').hidden=!(status.value==='closed'&&lead.followup);
  }
  status.onchange=sync;
  sync();
  editor.onsubmit=async event=>{
    event.preventDefault();
    const submit=editor.querySelector('button');
    if(submit.disabled)return;
    submit.disabled=true;
    try{
      const payload={action:'update',id:String(lead.id),status:status.value};
      if(followup && !followup.disabled)payload.followup=followup.value;
      await postAction('/api/action/leads',payload);
      window.dispatchEvent(new Event('workspace:changed'));
    }catch(error){
      reportError(editor.querySelector('[role=status]'),error);
      submit.disabled=false;
    }
  };
}

// Scheduled rows don't carry the full editable lead. Re-read before editing.
export async function editScheduled(lead,show){
  const {getJSON}=await import('./common.js');
  const body=show(lead.name,'<p>Opening enquiry…</p>');
  const notice=body.querySelector('p');
  try {
    const data=await getJSON('/api/view/leads');
    if(!notice.isConnected || !body.closest('dialog')?.open)return;
    const current=data.rows.find(r=>r.id===lead.id);
    if(current)editLead(current,data.columns,show);
    else notice.textContent='This enquiry is no longer in the inbox.';
  } catch(error){
    if(notice.isConnected)notice.textContent=error.message==='signed-out'?'Please sign in again.':'Unable to open this enquiry.';
  }
}

function card(l,i,j){
  return `<button type="button" class="dl-card" data-lead="${i}" draggable="${active(l)}" data-order="${Math.min(j,4)}">
    <span class="dl-person"><span class="dl-avatar" aria-hidden="true">${initials(l.name)}</span><span>${esc(l.name)}</span><small>${esc(l.source)}</small></span>
    <b>${esc(l.course)}</b>
    <span class="ov-state ${l.permission==='Allowed'?'ov-done':l.permission==='Opted out'?'ov-pending':'ov-progress'}">${esc(l.permission)}</span>
    <span class="dl-meta"><span>#${esc(l.id)}</span><small>${icon('calendar')}${esc(l.followup||'Not scheduled')}</small></span>
  </button>`;
}

export function leads(data) {
  const sources=[...new Set(data.rows.map(r=>r.source))];
  return `<div class="dl-board dl-intro">
    ${metrics(data.stats,['leads','calendar','inbox','settings'])}
    <div class="dl-rail">
      <div class="dl-sources" role="group" aria-label="Filter leads by source">
        <button type="button" data-src="" aria-pressed="true">All sources</button>
        ${sources.map(s=>`<button type="button" data-src="${esc(s)}" aria-pressed="false">${esc(s)}</button>`).join('')}
      </div>
      <span class="dl-results" aria-live="polite"></span>
      <label class="dl-find">${icon('search')}<input type="search" placeholder="Search leads" aria-label="Search leads" autocomplete="off"></label>
      <a class="dl-add" href="/leads">+ Add or import</a>
    </div>
    <div class="dl-lanes" role="region" aria-label="Lead pipeline. Open a lead to review or edit it." tabindex="0"></div>
    ${actions(['/drafts','Prepare reply','inbox'],['/ledger','Record enrollment','fees'])}
  </div>`;
}

export function bindLeads(root,data,show){
  const filter=root.querySelector('.dl-find input'), board=root.querySelector('.dl-lanes');
  let source='', dragged=null;
  function paint(){
    const ids=data.rows.map((_,i)=>i).filter(i=>(!source||data.rows[i].source===source)&&find(data.rows[i],filter.value));
    root.querySelector('.dl-results').textContent=ids.length+' of '+data.rows.length+' leads';
    board.innerHTML=stages.map((stage,i)=>{
      const group=ids.filter(index=>data.rows[index].status===stage);
      return `<section class="dl-lane" data-stage="${i}" aria-label="${stage}">
        <div class="dl-lane-title"><i></i>${stage}<span>${group.length}</span></div>
        <div class="dl-meter" aria-hidden="true"><i></i></div>
        ${group.map((index,j)=>card(data.rows[index],index,j)).join('')||'<p class="dl-empty">No leads</p>'}
      </section>`;
    }).join('');
    board.querySelectorAll('.dl-lane').forEach(lane=>{
      lane.querySelector('.dl-meter i').style.width=(lane.querySelectorAll('.dl-card').length/Math.max(1,ids.length)*100)+'%';
    });
  }
  filter.oninput=paint;
  root.querySelectorAll('[data-src]').forEach(b=>b.onclick=()=>{
    root.querySelectorAll('[data-src]').forEach(c=>c.setAttribute('aria-pressed',String(b===c)));
    source=b.dataset.src;
    paint();
  });
  board.onclick=e=>{
    const button=e.target.closest('[data-lead]');
    if(button)editLead(data.rows[+button.dataset.lead],data.columns,show);
  };
  // Drag suggests a stage. It does not bypass confirmation or create an enrollment.
  board.ondragstart=e=>{
    const button=e.target.closest('[data-lead]');
    if(!button?.draggable)return;
    dragged=data.rows[+button.dataset.lead];
    e.dataTransfer.setData('text/plain','DITR lead');
    e.dataTransfer.effectAllowed='move';
  };
  const target=e=>stages[+e.target.closest('[data-stage]')?.dataset.stage];
  board.ondragover=e=>{if(dragged && options(dragged).includes(target(e)))e.preventDefault();};
  board.ondrop=e=>{
    if(!dragged)return;
    e.preventDefault();
    const stage=target(e);
    if(options(dragged).includes(stage)&&stage!==dragged.status)editLead(dragged,data.columns,show,stage);
    dragged=null;
  };
  board.ondragend=()=>{dragged=null;};
  paint();
}
