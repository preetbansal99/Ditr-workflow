import {actions, bindTable, esc, fields, metrics, statusClass, tableView} from './common.js';
import {icon} from './icons.js';

const destination = kind => kind==='Lead' ? ['#leads','Open leads','leads'] :
  /ad draft|spend report/i.test(kind) ? ['#ads','Open ads','ads'] : ['#fees','Open fees','fees'];

export function activityDetails(show, data, row){
  show(row.label, fields(data.columns,row)+actions(destination(row.kind)));
}

export function activity(data){
  const feed=data.rows.slice(0,6).map((r,i)=>{
    const category=destination(r.kind)[2];
    const mood=statusClass(r.status);
    return `<button type="button" data-feed="${i}" class="${mood==='ov-done'?'ac-ok':mood==='ov-pending'?'ac-wait':'ac-busy'}">
      <i></i><span class="ac-category">${icon(category)}</span>
      <span><strong>${esc(r.label)}</strong><small>${esc(r.when)}</small></span>
      <b>${esc(r.status)}</b></button>`;
  }).join('');
  return `<div class="ac-wrap">${metrics(data.stats,['leads','fees','fees','activity'])}
    <div class="ac-grid"><div class="ov feed-table">${tableView(data,'Activity records')}</div>
    <aside class="ac-feed"><h2>Latest activity</h2>${feed || '<p>No records yet.</p>'}</aside></div>
  </div>`;
}
export function bindActivity(root,data,show){
  bindTable(root.querySelector('.record-table'),data,row=>activityDetails(show,data,row));
  root.querySelectorAll('[data-feed]').forEach(b=>b.onclick=()=>activityDetails(show,data,data.rows[+b.dataset.feed]));
}

const draftColumns=[{key:'name',label:'Name'},{key:'campaign',label:'Campaign'},{key:'channel',label:'Channel'},{key:'budget',label:'Budget'}];
export function ads(data){
  return metrics(data.stats,['ads','activity','leads','fees'])+
    actions(['/ads','Manage ads & spend','ads'],['/leads','Import leads','leads'])+
    '<div class="ov tables">'+tableView(data,'Campaign performance','campaign')+
    tableView({columns:draftColumns,rows:data.drafts},'Campaign drafts','channel')+'</div>';
}
export function bindAds(root,data,show){
  const [performance,drafts]=root.querySelectorAll('.record-table');
  bindTable(performance,data,r=>show(r.campaign,fields(data.columns,r)+actions(['/ads','Open ad reports','ads'])));
  bindTable(drafts,{columns:draftColumns,rows:data.drafts},r=>show(r.name,fields(draftColumns,r)+actions(['/ads','Manage drafts','ads'])));
}
