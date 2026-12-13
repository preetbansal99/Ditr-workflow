import {icon} from './icons.js';
import {actions,esc} from './common.js';

// Code-only icons. No reference assets, credential fields or device integrations.
const marks = {
  lock:'<rect x="6" y="11" width="16" height="13" rx="3"/><path d="M9 11V8a5 5 0 0 1 10 0v3M14 16v3"/>',
  paint:'<path d="M14 3a11 11 0 1 0 0 22c2 0 3-2 2-4s.5-4 3-4h2a4 4 0 0 0 4-4C25 7 20 3 14 3Z"/><path d="M8 13h.1M11 9h.1M16 8h.1M20 12h.1" stroke-width="3"/>',
  motion:'<path d="M14 3c1.3 7 4 9.5 11 11-7 1.5-9.7 4-11 11-1.3-7-4-9.5-11-11 7-1.5 9.7-4 11-11Z"/>',
  replay:'<path d="M5 5v7h7M5 12a10 10 0 1 1 0 6"/>',
  check:'<path d="m5 15 6 5 12-13" stroke-width="2.25"/>',
  play:'<path d="m8 5 14 9-14 9Z" stroke-width="2.25"/>',
};
const glyph = name => Object.hasOwn(marks,name)
  ? '<svg aria-hidden="true" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'+marks[name]+'</svg>'
  : icon(name);
const sections = [
  ['general','settings','General','Language, currency and region'],
  ['services','inbox','Connections','ChatGPT, WhatsApp and Meta'],
  ['security','lock','Security','Access and device data'],
  ['appearance','paint','Appearance','Theme, palette and motion']
];
const paletteNames = ['spectrum','citrus','lagoon','berry'];
const stripes = '<i></i>'.repeat(4);
let pendingFocus = '';
const titleCase = str => str[0].toUpperCase()+str.slice(1);
const box = name => '<span class="st-icon">'+glyph(name)+'</span>';
const check = '<span class="st-check">'+glyph('check')+'</span>';
const toggle = (id,label,on) => '<button type="button" class="st-switch" id="st-'+id+'" role="switch" aria-checked="'+on+'" aria-label="'+label+'"><i></i></button>';
const row = (mark,title,sub,control='') => '<div class="st-row">'+box(mark)+'<div class="st-text"><strong>'+title+'</strong><small>'+sub+'</small></div>'+control+'</div>';

function appearance() {
  return `<h2>Appearance</h2>
    <p>Choose a theme and colour palette for your dashboard.</p>
    <div class="st-group" role="group" aria-label="Theme">
      <h3>Theme</h3><div class="st-previews">
        ${['light','dark'].map(name => `<button type="button" id="st-${name}" data-st-theme="${name}" aria-pressed="false">
          <span class="st-mini" aria-hidden="true">${stripes}</span>
          <span class="st-label">${glyph(name)}${titleCase(name)}${check}</span>
        </button>`).join('')}
      </div>
    </div>
    <div class="st-group" role="group" aria-label="Colour palette">
      <h3>Colour palette</h3><div class="st-colours">
        ${paletteNames.map(name => `<button type="button" id="st-${name}" data-st-palette="${name}" aria-pressed="false">
          <span class="st-stripes" aria-hidden="true">${stripes}</span>
          <span class="st-label"><span class="st-dots" aria-hidden="true">${stripes}</span>${titleCase(name)}${check}</span>
        </button>`).join('')}
      </div>
    </div>
    <div class="st-group">
      <h3>Motion</h3>
      ${row('motion','Reduce motion','Turn off entrance and theme animations.',toggle('reduced','Reduce motion',false))}
      ${row('replay','Intro animation','Play the dashboard reveal again.','<button type="button" id="st-replay">'+glyph('play')+'Replay</button>')}
    </div>`;
}

const panels = {
  general: data => `<h2>General</h2><p>Workspace settings and counts for ${esc(data.as_of)}.</p>
    <dl class="st-defaults"><dt>Language</dt><dd>English (India)</dd>
      ${data.stats.map(stat=>'<dt>'+esc(stat.label)+'</dt><dd>'+esc(stat.value)+' · '+esc(stat.note)+'</dd>').join('')}
    </dl>`,
  services: data => `<h2>Connections</h2><p>These modes describe the current prototype.</p>
    <div class="st-group">
      ${data.rows.map((item,i)=>row(['settings','inbox','ads','fees'][i],esc(item.label)+' · '+esc(item.value),esc(item.note))).join('')}
    </div>
    ${actions(['/tools','ChatGPT tools','settings'],['#inbox','Open inbox','inbox'],['/ads','Manage ads','ads'])}`,
  security: () => `<h2>Security</h2><p>Owner access only. Use fictional records for testing.</p>
    <div class="st-group">
      ${row('lock','Owner session','Sign out from the account menu when finished. Keep your backups private.')}
      ${row('paint','Appearance','Only display preferences are kept in browser storage.')}
    </div>
    ${actions(['/backup','Download backup','fees'])}`,
  appearance
};

export function settings(data) {
  return `<div class="st-layout">
    <div class="st-tabs" role="tablist" aria-label="Settings sections" aria-orientation="vertical">
      ${sections.map(([id,mark,title,subtitle]) => `<button type="button" role="tab" id="st-tab-${id}" aria-controls="st-pane-${id}" aria-selected="${id==='appearance'}" tabindex="${id==='appearance'?0:-1}">
        ${box(mark)}<span class="st-text"><strong>${title}</strong><small>${subtitle}</small></span>
      </button>`).join('')}
    </div>
    ${sections.map(([id]) => `<section role="tabpanel" aria-labelledby="st-tab-${id}" id="st-pane-${id}" tabindex="0" ${id==='appearance'?'':'hidden'}>${panels[id](data)}</section>`).join('')}
  </div>`;
}

export function bindSettings(root,api) {
  const area = root.querySelector('.st-layout');
  const tabs = [...area.querySelectorAll('[role=tab]')];
  const panes = [...area.querySelectorAll('[role=tabpanel]')];
  const selection = index => {
    tabs.forEach((tab,i) => {
      tab.setAttribute('aria-selected',String(i===index));
      tab.tabIndex = i===index?0:-1;
      panes[i].hidden = i!==index;
      panes[i].setAttribute('data-st-enter',String(i===index));
    });
  };
  tabs.forEach((tab,index) => {
    tab.onclick=()=>selection(index);
    tab.onkeydown=event=>{
      const next={ArrowLeft:index-1,ArrowUp:index-1,ArrowRight:index+1,ArrowDown:index+1,Home:0,End:tabs.length-1}[event.key];
      if(typeof next!=='number')return;
      event.preventDefault();
      const destination=(next+tabs.length)%tabs.length;
      selection(destination);
      tabs[destination].focus();
    };
  });
  const options = [
    ['data-st-theme',api.theme,api.setTheme],
    ['data-st-palette',api.palette,api.setPalette]
  ];
  for (const [attr,current,set] of options) {
    const items = area.querySelectorAll('['+attr+']');
    items.forEach(button => {
      const choice = button.getAttribute(attr);
      button.setAttribute('aria-pressed',String(choice===current));
      button.onclick = event => {
        if(button.getAttribute('aria-pressed')==='true')return;
        pendingFocus=button.id;
        set(choice,event);
      };
    });
  }
  const reduced = area.querySelector('#st-reduced');
  const replay = area.querySelector('#st-replay');
  const systemReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  reduced.setAttribute('aria-checked',String(api.reduced||systemReduced));
  if (systemReduced) {
    reduced.disabled=true;
    reduced.parentElement.querySelector('small').textContent='Enabled by your device’s motion setting.';
  }
  replay.disabled=api.reduced||systemReduced;
  if(replay.disabled)replay.parentElement.querySelector('small').textContent='Replay is off while motion is reduced.';
  reduced.onclick=event=>{
    pendingFocus=reduced.id;
    api.setReduced(!api.reduced,event);
  };
  replay.onclick=()=>api.replay();
  if (pendingFocus) {
    area.querySelector('#'+pendingFocus)?.focus({preventScroll:true});
    pendingFocus='';
  }
}
