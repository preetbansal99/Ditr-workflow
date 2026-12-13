import {actions,esc,find,initials,metrics,postAction,reportError} from './common.js';

const inbound=messages=>messages.filter(m=>m.direction==='inbound').reverse();
const byParent=(messages,id)=>messages.filter(m=>m.message_id===id&&m.direction==='outbound');
const stamp=at=>new Date(at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'numeric',minute:'2-digit'})+' IST';
function summary(messages){
  const requests=inbound(messages);
  return metrics([
    {label:'Incoming',value:requests.length,note:'Sample messages'},
    {label:'Open',value:requests.filter(m=>m.can_reply).length,note:'Eligible to reply'},
    {label:'Drafts',value:messages.filter(m=>m.status==='draft'&&m.can_reply).length,note:'Awaiting review'},
    {label:'Reviewed',value:messages.filter(m=>m.status==='simulated').length,note:'Simulated · not sent'}
  ],['inbox','leads','fees','activity']);
}
export function inbox(data){
  return `<div class="message-metrics">${summary(data.messages)}</div>
    ${actions(['/drafts','Reply templates','inbox'],['/tools','ChatGPT tools','settings'])}
    <div class="inbox-layout">
      <section class="shell-card mailbox" aria-label="Message queue">
        <h2>Messages</h2>
        <input type="search" class="record-search" placeholder="Search messages" autocomplete="off" aria-label="Search messages">
        <div class="fee-filters" role="group" aria-label="Message filters">
          <button type="button" data-mode="all" aria-pressed="true">All</button>
          <button type="button" data-mode="open" aria-pressed="false">Open</button>
          <button type="button" data-mode="draft" aria-pressed="false">Drafts</button>
        </div>
        <div class="mail-list"></div>
      </section>
      <section class="shell-card thread" aria-label="Reply review"></section>
    </div>
    <p class="inbox-status" role="status"></p>`;
}
function conversation(m,replies,text){
  const draft=replies.find(r=>r.status==='draft');
  const history=replies.filter(r=>r.status==='simulated');
  return `<h2>${esc(m.contact)}</h2>
    <p class="thread-time">${esc(stamp(m.at))}</p>
    <div class="bubble">${esc(m.text)}</div>
    ${history.map(r=>'<div class="bubble outgoing">'+esc(r.text)+'<small>Simulated · not sent</small></div>').join('')}
    ${m.can_reply?`
      <form class="draft-form">
        <label for="reply-text">Your reply</label>
        <textarea id="reply-text" rows="5" required autocomplete="off" maxlength="4096" placeholder="Write a reply or paste a reviewed draft…">${esc(text??draft?.text??'')}</textarea>
        <div class="action-row"><button class="action" type="submit">Save draft</button>
        ${draft ? '<button type="button" data-approve class="action">Approve simulation</button>':''}</div>
        <p>${draft?'Review the saved text before approving. Save any edits first.':'Save a draft to review it before simulating a reply.'} No message will be sent.</p>
      </form>`:'<p>'+esc(m.reason||'Replies are blocked.')+'</p>'}
    ${m.permission!=='opted_out'?'<button type="button" class="plain-button" data-optout>Record opt-out</button>':''}`;
}
export function bindInbox(root,data,show){
  let messages=data.messages, selected=null, mode='all', busy=false;
  const list=root.querySelector('.mail-list'), thread=root.querySelector('.thread');
  const search=root.querySelector('.record-search'), status=root.querySelector('.inbox-status');
  // Edits live only in this view; never cache draft contents in browser storage.
  const edits=new Map();
  function choose(m){
    selected=m;
    list.querySelectorAll('[data-message]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.message===m.id)));
    const replies=byParent(messages,m.id);
    const draft=replies.find(r=>r.status==='draft');
    thread.innerHTML=conversation(m,replies,edits.get(m.id));
    const form=thread.querySelector('.draft-form');
    if(form){
      const text=form.querySelector('textarea'), save=form.querySelector('[type=submit]'), approve=form.querySelector('[data-approve]');
      const sync=()=>{
        const changed=text.value.trim()!==draft?.text;
        save.disabled=!text.value.trim()||!changed;
        if(approve)approve.disabled=changed||!draft.can_reply;
      };
      text.oninput=()=>{edits.set(m.id,text.value);sync();};
      sync();
      form.onsubmit=event=>{
        event.preventDefault();
        if(!save.disabled)submit({action:'draft',message_id:m.id,text:text.value.trim()});
      };
      if(approve)approve.onclick=()=>{
        if(approve.disabled||text.value.trim()!==draft.text)return;
        const body=show('Approve simulation?',`<p>${esc(m.contact)}</p><div class="bubble">${esc(draft.text)}</div><p>This records a simulated reply. Nothing will be sent to WhatsApp.</p><button class="action" type="button" data-confirm>Confirm simulation</button>`);
        body.querySelector('[data-confirm]').onclick=()=>{
          body.closest('dialog').close();
          submit({action:'approve_simulated',message_id:m.id,draft_id:draft.id});
        };
      };
    }
    const suppress=thread.querySelector('[data-optout]');
    if(suppress)suppress.onclick=()=>{
      const body=show('Record opt-out?',`<p>Block further replies and clear any scheduled follow-up for ${esc(m.contact)}. This affects the linked lead, too.</p><button class="action" type="button" data-confirm>Confirm opt-out</button>`);
      body.querySelector('[data-confirm]').onclick=()=>{
        body.closest('dialog').close();
        submit({action:'opt_out',message_id:m.id});
      };
    };
  }
  function paint(){
    const rows=inbound(messages).filter(m=>find(m,search.value) && (mode==='all'||(m.can_reply&&(mode==='open'||byParent(messages,m.id).some(r=>r.status==='draft')))));
    list.innerHTML=rows.map((m,i)=>`<button type="button" data-message="${esc(m.id)}">
      <span class="fee-avatar fee-shade-${i%6}" aria-hidden="true">${initials(m.contact)}</span>
      <span><b>${esc(m.contact)}</b><small>${esc(m.text)}</small></span><span class="mail-state">${m.can_reply?(byParent(messages,m.id).some(r=>r.status==='draft')?'Draft':'Open'):m.permission==='opted_out'?'Opted out':m.reason==='Reply already reviewed.'?'Reviewed':'Blocked'}</span>
    </button>`).join('')||'<p>No matching messages.</p>';
    if(rows.length)choose(rows.find(m=>m.id===selected?.id)||rows.find(m=>m.can_reply)||rows[0]);
    else thread.textContent='No message selected.';
  }
  async function submit(payload){
    if(busy)return;
    busy=true;
    root.querySelector('.inbox-layout').inert=true;
    status.textContent='Saving…';
    try {
      const updated=await postAction('/api/inbox',payload);
      if(!root.isConnected)return;
      if(updated.mode!=='simulation'||!Array.isArray(updated.messages))throw new Error('invalid-inbox');
      messages=updated.messages;
      edits.delete(payload.message_id);
      root.querySelector('.message-metrics').innerHTML=summary(messages);
      paint();
      status.textContent=payload.action==='draft'?'Draft saved. No message sent.':payload.action==='opt_out'?'Opt-out recorded.':'Simulated reply recorded. No message sent.';
    } catch(error){
      reportError(status,error);
    } finally {
      busy=false;
      root.querySelector('.inbox-layout').inert=false;
    }
  }
  search.oninput=paint;
  list.onclick=e=>{
    const el=e.target.closest('[data-message]');
    if(el){status.textContent='';choose(messages.find(m=>m.id===+el.dataset.message));}
  };
  root.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{
    root.querySelectorAll('[data-mode]').forEach(c=>c.setAttribute('aria-pressed',String(c===b)));
    mode=b.dataset.mode;
    paint();
  });
  paint();
}
