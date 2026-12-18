const hu = {title:'Korlátozás aktív.', desktop:'Indítsd el a Keep Improving asztali alkalmazást a megnyitás céljának kiválasztásához.', extra:n=>`Még ${n} perc`, back:'Visszatérés az oldalra',
  pause:t=>`Szünetből hátra: ${t}`, onceBreak:'Egyszer kérhetsz mentési időt. Utána indul a teljes szünet.', once:'Ez a hosszabbítás keretenként naponta egyszer kérhető.', error:'Most nem oldható fel. Ellenőrizd a figyelőben.',
  generic:'Ezt az oldalt aktív fókusztiltás vagy kerethez tartozó szabály korlátozza.'};
const en = {title:'Restriction active.', desktop:'Start the Keep Improving desktop application to choose why you are opening this website.', extra:n=>`Another ${n} minutes`, back:'Return to the website',
  pause:t=>`Break remaining: ${t}`, onceBreak:'You can request save time once. The full break starts afterwards.', once:'This allowance is available once per budget per day.', error:'Cannot unlock now. Check the monitor.',
  generic:'A focus rule or budget action restricts this website.'};
let text=hu, rendered='', refreshing=null, choosing=false;
function showChoice(value) {
  const choices=document.getElementById('opening-choices');
  choices.hidden=!value;
  document.querySelector('main').classList.toggle('purpose',!!value);
  const signature=JSON.stringify([value,text===hu]);
  if(signature===rendered)return;
  rendered=signature; choices.replaceChildren();
  if(!value)return;
  for(const option of value.options) {
    const button=document.createElement('button'),detail=document.createElement('small');
    button.type='button';
    button.textContent=option.label;
    const balance=option.remaining==null ? (text===hu?'Korlátlan számú megnyitás':'Unlimited openings')
      : option.remaining===0 ? (text===hu?'Elfogytak a mai megnyitások':'No visits left today')
      : (text===hu?`Ma még ${option.remaining} / ${option.limit} alkalom`:`${option.remaining} of ${option.limit} visits left today`);
    const reason=option.locked_until<0 ? (text===hu?'Mára elfogyott az időkeret':'Daily time used up')
      : option.locked_until>0 ? (text===hu?'A szünet után választható':'Available after the break') : option.pending||'';
    detail.textContent=reason && option.remaining!=null ? balance+' · '+reason : reason||balance;
    button.append(detail);
    button.disabled=!!option.locked_until||!!option.pending||option.remaining===0;
    button.addEventListener('click',async()=>{
      if(choosing||button.disabled||!button.isConnected)return;
      choosing=true;
      for(const control of choices.children)control.disabled=true;
      const result=await chrome.runtime.sendMessage({action:'choice.blocked.accept',visit:value.visit,budget:value.budget,step:value.step,choice:option.id}).catch(()=>null);
      choosing=false;
      document.getElementById('status').textContent=result?.ok?'':text.error;
      rendered=''; await refresh();
    });
    choices.append(button);
  }
}
function refresh() {
  if(choosing)return;
  if(!refreshing)refreshing=readStatus().finally(()=>{refreshing=null;});
  return refreshing;
}
async function readStatus() {
  const state = await chrome.runtime.sendMessage({action:'status'}).catch(()=>({ok:false}));
  if(choosing || state?.returning)return;
  // Give this cover entry its own recovery token without adding a second
  // Back step for the same navigation.
  if(/^[a-f0-9]{32}$/.test(state?.key || '') && !new URL(location.href).searchParams.has('key')) {
    const url=new URL(location.href);url.searchParams.set('key',state.key);
    history.replaceState(null,'',url.href);
  }
  text = state?.language === 'en' ? en : hu;
  document.documentElement.lang = text === hu ? 'hu' : 'en';
  document.getElementById('heading').textContent = state?.choice?.question || text.title;
  document.getElementById('reason').textContent = state?.choice?.name || (state?.requires_desktop ? text.desktop : state?.names?.join(' • ') || text.generic);
  showChoice(state?.choice);
  const once = document.getElementById('once');
  once.hidden = !(state?.minutes > 0);
  once.textContent = once.hidden ? '' : state.break_until ? text.onceBreak : text.once;
  const status = document.getElementById('status');
  const remaining = Math.max(0, Math.ceil((state?.break_until || 0) - Date.now()/1000));
  if (remaining) { status.textContent = text.pause(`${Math.floor(remaining/60)}:${String(remaining%60).padStart(2,'0')}`); status.dataset.breakCountdown = 'true'; }
  else if (status.dataset.breakCountdown === 'true') { status.textContent = ''; status.dataset.breakCountdown = 'false'; }
  const extra = document.getElementById('extra'); extra.hidden = !!state?.choice || !state?.minutes;
  extra.textContent = text.extra(state?.minutes || 0);
  const back = document.getElementById('return'); back.hidden = !state?.ok || !!state.kind; back.textContent = text.back;
}
async function act(action) {
  document.getElementById('extra').disabled = true;
  const result = await chrome.runtime.sendMessage({action}).catch(()=>({ok:false}));
  if (!result?.ok) document.getElementById('status').textContent = text.error;
  document.getElementById('extra').disabled = false; await refresh();
}
document.getElementById('extra').addEventListener('click',()=>act('extend'));
document.getElementById('return').addEventListener('click',()=>act('return'));
refresh(); setInterval(refresh,2000);
