/* DITR demo only. All amounts describe proposed course fees, not cash received.
   No network, account, ledger or storage calls. Closing the page resets the board. */
const stages = ['New lead','Qualified','Counselling','Follow-up','Enrolled'];
const weights = [.10,.30,.55,.80,1];
const sources = ['Meta','Referral','Website','Walk-in','Event'];
const abbreviations = ['M','RF','W','WI','EV'];
const tones = ['var(--accent)','var(--color-2)','var(--color-3)','var(--color-4)','#23a858'];
const avatars = ['#6d36cc','#d33b54','#0f897b','#ac6810','#296bc0'];
const day = () => '2026-12-13'; // Fixed date shared by the fictional December snapshot.
const adjust = (date,n) => new Date(Date.parse(date)+86400000*n).toISOString().slice(0,10);
const dateLabel = date => new Date(date).toLocaleDateString('en-IN',{day:'numeric',month:'short',timeZone:'UTC'});
// [fictional name, sample course, fee, source, stage, region, days until follow-up]
const rows = [
  ['Anya Shah','Digital marketing',12000,0,0,'Noida',2],
  ['Dev Malik','UI design',18000,0,0,'Delhi',1],
  ['Sam Roy','Web development',24000,0,0,'Pune',3],
  ['Ina Khan','Data analytics',21000,1,0,'Agra',0],
  ['Jay Dutta','Graphic design',16000,3,0,'Noida',5],
  ['Ria Jain','SEO essentials',7500,1,1,'Meerut',1],
  ['Ishaan Rao','Web development',24000,4,1,'Delhi',4],
  ['Tia Sethi','Data analytics',21000,0,1,'Jaipur',0],
  ['Kabir Paul','UI design',18000,0,1,'Delhi',3],
  ['Mira Sen','Graphic design',16000,0,2,'Mumbai',1],
  ['Arya Nair','UI design',18000,2,2,'Pune',0],
  ['Raj Mehta','Digital marketing',12000,4,2,'Noida',2],
  ['Jai Ali','SEO essentials',7500,1,2,'Delhi',3],
  ['Anika Jain','Data analytics',21000,0,3,'Lucknow',2],
  ['Neil Das','Web development',24000,0,3,'Agra',1],
  ['Aarav Jha','UI design',18000,3,3,'Delhi',0],
  ['Neha Bisht','Digital marketing',12000,0,0,'Delhi',2],
  ['Leena Singh','SEO essentials',7500,0,0,'Agra',4],
  ['Nayan Puri','UI design',18000,0,1,'Noida',0],
  ['Jatin Seth','Data analytics',21000,0,1,'Patna',2],
  ['Om Prasad','Graphic design',16000,0,2,'Delhi',1],
  ['Abha Rana','Web development',24000,0,2,'Pune',2],
  ['Parul Sharma','Data analytics',21000,0,3,'Kota',4],
  ['Rishi Dey','UI design',18000,0,3,'Jaipur',1],
  ['Anaya Rao','Course B',6000,0,4,'Noida',0],
  ['Rohan Patel','Course B',6000,0,4,'Delhi',-1],
  ['Sana Khan','Course A',6000,0,4,'Pune',-2],
  ['Aarav Shah','Course B',6000,0,4,'Jaipur',-3],
  ['Ishita Jain','Course A',6000,0,4,'Agra',-4],
  ['Kabir Arora','Course B',6000,0,4,'Delhi',-5],
  ['Meera Iyer','Course A',6000,0,4,'Noida',-6],
  ['Dev Kapoor','Course B',6000,0,4,'Surat',-7],
  ['Diya Sethi','Course A',6000,1,4,'Pune',-2],
  ['Nikhil Verma','Course B',6000,2,4,'Kota',-2],
  ['Tanya Roy','Course A',6000,3,4,'Meerut',-9],
  ['Siddharth Bose','Course A',6000,4,4,'Delhi',-10]
].map(([name,course,value,source,stage,region,offset],i) =>
  ({id:i+1,name,course,value,source,stage,region,date:adjust(day(),offset)}));
const svgs = {
  layers:'<path d="m3 7 9-5 9 5-9 5zM3 12l9 5 9-5M3 17l9 5 9-5"/>',
  rise:'<path d="m2 17 7-7 4 4 8-8m-7 0h7v7"/>',
  cup:'<path d="M7 3h10v6a5 5 0 0 1-10 0zm5 11v4m-3 0h6l1 3H8zM7 5H3v2q0 5 5 5m9-7h4v2q0 5-5 5"/>',
  rate:'<path d="M10 3a9 9 0 1 0 11 11H10V3Zm4-1v8h8a9 9 0 0 0-8-8Z"/>',
  search:'<circle cx="10" cy="10" r="7.5"/><path d="m16 16 5 5"/>',
  time:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  plus:'<path d="M12 4v16M4 12h16"/>',
  close:'<path d="M6 6l12 12m0-12L6 18"/>'
};
const svg = name => '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8">'+svgs[name]+'</svg>';
const safe = x => String(x).replace(/[&<>"']/g, s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
const rupees = x => '₹'+Math.round(x).toLocaleString('en-IN');
const short = x => x>=1000000?'₹'+Number((x/100000).toFixed(1))+'L':x>=1000?'₹'+Number((x/1000).toFixed(1))+'k':rupees(x);
const total = list => list.reduce((sum,lead)=>sum+lead.value,0);
const initials = name => safe(name.split(/\s+/).slice(0,2).map(s=>Array.from(s)[0]).join('').toUpperCase());
const avatar = (idx,content) => '<span class="dl-avatar" aria-hidden="true" style="--dl-tint:'+avatars[idx%avatars.length]+'">'+content+'</span>';
const due = lead => lead.stage===4 ? 'Joined '+dateLabel(lead.date) :
  lead.date===day()?'Due today':(lead.date<day()?'Late · ':'Due ')+dateLabel(lead.date);
function stats(list) {
  const open = list.filter(l=>l.stage!==4), won = list.filter(l=>l.stage===4);
  return [
    ['layers','Open pipeline',total(open),open.length+(open.length===1?' lead':' leads'),0],
    ['rise','Weighted forecast',open.reduce((sum,l)=>sum+l.value*weights[l.stage],0),'Based on stage',1],
    ['cup','Enrolled value',total(won),won.length+(won.length===1?' student':' students'),4],
    ['rate','Conversion',list.length?Math.round(won.length/list.length*100):null,'Enrolled / all leads',2]
  ];
}
const valueText = (v,i) => v===null?'—':i===3?Math.round(v)+'%':short(v);
function metrics(list){
  return stats(list).map(([icon,label,value,detail,tone],i)=>`
    <div class="dl-metric" style="--dl-tone:${tones[tone]};--dl-i:${i}">
      <div><span>${svg(icon)}</span>${label}</div>
      <strong title="${i===3?valueText(value,i):rupees(value)}">${valueText(value,i)}</strong>
      <small>${detail}</small>
    </div>`).join('');
}
function card(l,j) {
  return `<button type="button" class="dl-card" data-lead="${l.id}" draggable="true" aria-label="Edit ${safe(l.name)}, ${safe(l.course)}, ${rupees(l.value)}, ${stages[l.stage]}, ${sources[l.source]}, ${due(l)}" style="--dl-j:${Math.min(j,4)}">
    <span class="dl-person">${avatar(l.id+1,initials(l.name))}<span>${safe(l.name)}</span><small>${sources[l.source]}</small></span>
    <b title="${safe(l.course)}">${safe(l.course)}</b>
    <strong>${rupees(l.value)}</strong>
    <span class="dl-meter" aria-hidden="true"><i style="width:${100*weights[l.stage]}%"></i></span>
    <span class="dl-meta">${avatar(l.source,initials(l.region))}<span>${safe(l.region)}</span><small>${svg(l.stage===4?'cup':'time')}${due(l)}</small></span>
  </button>`;
}
function lanes(list){
  const grouped=stages.map((_,i)=>list.filter(l=>l.stage===i));
  const max=Math.max(1,...grouped.map(total));
  return grouped.map((ls,i)=>`
    <section class="dl-lane" data-stage="${i}" aria-label="${stages[i]}" style="--dl-tone:${tones[i]};--dl-i:${i}">
      <div class="dl-lane-title"><i></i>${stages[i]}<span>${ls.length}</span><b title="${rupees(total(ls))}">${short(total(ls))}</b></div>
      <div class="dl-meter" aria-hidden="true"><i style="width:${total(ls)/max*100}%"></i></div>
      ${ls.map(card).join('')||'<p class="dl-empty">No leads</p>'}
    </section>`).join('');
}
export function leads(){
  return `<div class="dl-board dl-intro">
    <div class="dl-metrics">${metrics(rows)}</div>
    <div class="dl-rail">
      <div class="dl-sources" role="group" aria-label="Filter leads by source">
        <button type="button" data-src="-1" aria-pressed="true">All sources</button>
        ${sources.map((s,i)=>`<button type="button" data-src="${i}" aria-label="${s}" aria-pressed="false" title="${s}">${avatar(i,abbreviations[i])}</button>`).join('')}
      </div>
      <span class="dl-results" aria-live="polite">${rows.length} leads</span>
      <label class="dl-find">${svg('search')}<input type="search" placeholder="Search leads" aria-label="Search leads" maxlength="80"></label>
      <button type="button" class="dl-add">${svg('plus')} Add lead</button>
    </div>
    <div class="dl-lanes" role="region" aria-label="Lead pipeline. Open a lead to change its stage." tabindex="0">${lanes(rows)}</div>
    <div role="status" class="dl-status"></div>
    <dialog class="dl-modal" aria-labelledby="dl-title"></dialog>
  </div>`;
}
function formMarkup(item) {
  const choice = (field,id,label,selected)=>`<label><input type="radio" name="${field}" value="${id}" ${id===selected?'checked':''}><span style="--dl-tone:${tones[id]}">${label}</span></label>`;
  return `<form method="dialog" autocomplete="off">
    <header><div><h2 id="dl-title">${item.id?'Lead details':'New lead'}</h2><p>Use fictional details. Changes reset on refresh.</p></div>
      <button type="button" aria-label="Close" class="dl-close">${svg('close')}</button></header>
    <label>Student name<input name="person" type="text" placeholder="e.g. Isha Roy" maxlength="40" required autofocus value="${safe(item.name)}"></label>
    <div class="dl-pair">
      <label>Course<input name="course" required maxlength="48" placeholder="Course name" value="${safe(item.course)}"></label>
      <label>Fee estimate (₹)<input type="number" min="0" max="999999" step="1" required name="fee" placeholder="0" value="${item.value}"></label>
    </div>
    <fieldset class="dl-stage"><legend>Stage</legend>${stages.map((s,i)=>choice('stage',i,s,item.stage)).join('')}</fieldset>
    <div class="dl-pair">
      <label>City<input type="text" name="region" maxlength="30" placeholder="Optional" value="${safe(item.region)}"></label>
      <label><span class="dl-when">${item.stage===4?'Joined':'Follow-up'}</span><input type="date" name="date" value="${item.date}" min="2000-01-01" max="2100-12-31" required></label>
    </div>
    <fieldset class="dl-origin"><legend>Source</legend>${sources.map((s,i)=>choice('source',i,s,item.source)).join('')}</fieldset>
    <button type="submit" class="dl-save">${item.id?'Save changes':svg('plus')+' Add lead'}</button>
  </form>`;
}

export function bindLeads(root) {
  const board=root.matches?.('.dl-board')?root:root.querySelector('.dl-board');
  if(!board || board.dataset.bound) return;
  board.dataset.bound='true';
  const find=s=>board.querySelector(s);
  const grid=find('.dl-lanes'), summary=find('.dl-metrics'), search=find('.dl-find input'), modal=find('.dl-modal');
  let src=-1, dragged=null;
  const reduced=()=>matchMedia('(prefers-reduced-motion: reduce)').matches||!!board.closest('[data-motion="off"], [data-reduced="true"], .reduce-motion');
  if(!reduced()){
    const numbers=summary.querySelectorAll('strong');
    const counts=stats(rows);
    const start=performance.now();
    function animate(t) {
      if(!board.isConnected||!board.classList.contains('dl-intro')) return;
      if(reduced()){summary.innerHTML=metrics(rows);board.classList.remove('dl-intro');return;}
      let done=true;
      counts.forEach((stat,i)=>{
        const p=Math.min(1,Math.max(0,(t-start-190-i*50)/940));
        if(p<1)done=false;
        numbers[i].textContent=valueText(stat[2]*(1-(1-p)**3.6),i);
      });
      if(!done) requestAnimationFrame(animate);
    }
    requestAnimationFrame(animate);
  }
  function update(focus,announcement){
    board.classList.remove('dl-intro');
    const q=search.value.trim().toLowerCase();
    const visible=rows.filter(l=>(src===-1||l.source===src)&&
      [l.name,l.course,l.region,stages[l.stage],sources[l.source]].some(v=>v.toLowerCase().includes(q)));
    board.querySelectorAll('[data-src]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.src===src)));
    find('.dl-results').textContent=(src===-1?'':sources[src]+' · ')+visible.length+(visible.length===1?' lead':' leads');
    summary.innerHTML=metrics(visible);
    grid.innerHTML=lanes(visible);
    if(focus){
      const el=grid.querySelector('[data-lead="'+focus+'"]');
      if(el){el.focus({preventScroll:true}); el.scrollIntoView({block:'nearest',inline:'nearest'});}
      else search.focus({preventScroll:true});
    }
    if(announcement) find('.dl-status').textContent=announcement;
  }
  search.addEventListener('input',()=>update());
  find('.dl-sources').addEventListener('click',e=>{
    const b=e.target.closest('button[data-src]'); if(!b)return;
    src=+b.dataset.src; update();
  });
  function open(item={name:'',course:'',value:'',region:'',stage:0,source:src===-1?0:src,date:day()}){
    modal.innerHTML=formMarkup(item);
    const form=modal.querySelector('form');
    const f=form.elements;
    modal.querySelector('.dl-close').onclick=()=>modal.close();
    const validate=()=>{
      for(const name of ['person','course']) f[name].setCustomValidity(f[name].value.trim()?'':'Enter a value.');
      modal.querySelector('.dl-save').disabled=!form.checkValidity();
    };
    form.addEventListener('input',validate);
    form.addEventListener('change',e=>{
      if(e.target.name==='stage'){
        const enrolled=+f.stage.value===4;
        modal.querySelector('.dl-when').textContent=enrolled?'Joined':'Follow-up';
        if(enrolled && f.date.value>day()) f.date.value=day();
        f.date.max=enrolled?day():'2100-12-31';
      }
      validate();
    });
    form.addEventListener('submit',e=>{
      e.preventDefault();
      if(!form.reportValidity())return;
      const lead={id:item.id||rows.length+1,name:f.person.value.trim(),course:f.course.value.trim(),
        value:f.fee.valueAsNumber,stage:+f.stage.value,source:+f.source.value,region:f.region.value.trim()||'Online',date:f.date.value};
      if(item.id)Object.assign(item,lead); else rows.unshift(lead);
      modal.close(); search.value=''; if(lead.source!==src)src=-1;
      update(lead.id,lead.name+' saved in '+stages[lead.stage]);
    });
    if(item.stage===4) f.date.max=day();
    validate();
    modal.showModal();
  }
  modal.addEventListener('click',e=>{if(e.target===modal) modal.close();});
  find('.dl-add').addEventListener('click',()=>open());
  const getLead=e=>rows.find(l=>l.id===Number(e.target.closest('[data-lead]')?.dataset.lead));
  grid.addEventListener('click',e=>{const item=getLead(e); if(item)open(item);});
  const clearDrop=()=>grid.querySelectorAll('.dl-over').forEach(n=>n.classList.remove('dl-over'));
  grid.addEventListener('dragstart',e=>{
    dragged=getLead(e);
    if(!dragged)return;
    e.dataTransfer.effectAllowed='move'; e.dataTransfer.setData('text/plain',String(dragged.id));
    e.target.closest('[data-lead]').classList.add('dl-dragging');
  });
  grid.addEventListener('dragover',e=>{
    const lane=e.target.closest('[data-stage]'); if(!dragged||!lane)return;
    e.preventDefault(); e.dataTransfer.dropEffect='move';
    if(!lane.classList.contains('dl-over')){clearDrop();lane.classList.add('dl-over');}
  });
  grid.addEventListener('dragleave',e=>{if(!grid.contains(e.relatedTarget))clearDrop();});
  grid.addEventListener('dragend',()=>{
    dragged=null; clearDrop(); grid.querySelector('.dl-dragging')?.classList.remove('dl-dragging');
  });
  grid.addEventListener('drop',e=>{
    const lane=e.target.closest('[data-stage]'); if(!dragged||!lane)return;
    e.preventDefault();
    const item=dragged; dragged=null;
    const target=+lane.dataset.stage;
    if(target!==item.stage) {
      if(target===4||item.stage===4)item.date=day();
      item.stage=target;
      rows.splice(rows.indexOf(item),1);
      const before=getLead(e), idx=before?rows.indexOf(before):-1;
      rows.splice(idx<0?0:idx,0,item);
    }
    update(item.id,item.name+' moved to '+stages[item.stage]);
  });
}
