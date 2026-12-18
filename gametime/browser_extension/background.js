importScripts('sites.js','media.js','policy.js', 'dashboard_update.js', 'local_update.js', 'continuity.js','site-choices.js');
const continuity = new BrowserContinuityWorker();
const websiteChoices = new WebsiteChoices();
let timer, busy = false, rerun = false, signature = '', leaseUntil = 0, mediaPlaying=false;
let activityEpoch = 0;
function activityChanged() { activityEpoch++; sync(); }
let policy = {active: false, tracking: true, allow: [], block: [], mode: 'blocklist'};
let reportsChoiceCover=false,reportsChoiceTime=false;
let blockedTabs = {};
// A pending request belongs to a different document than tabs.query().url.
// Do not let a refresh on the old page erase or act on its destination.
const navigating=new Map(), navigationWork=new Map();
function journalNavigation(id, action) {
  const work=(navigationWork.get(id) || restored).then(action).catch(()=>{});
  navigationWork.set(id,work);
  return work.finally(()=>{if(navigationWork.get(id)===work)navigationWork.delete(id);});
}
let returnPages = {}, savedReturns = '', savedBlocked;
function validRecord(record) {
  return record && typeof record.host==='string' && record.host && /^[a-f0-9]{32}$/.test(record.token || '') && typeof record.url === 'string' &&
    record.url.length <= 32768 && publicHost({url:record.url}) === record.host;
}
function blockKey(url) {
  try {
    if (/^http:\/\/127\.0\.0\.1:\d{1,5}\/browser-update#[a-f0-9]{32}$/.test(url)) return url.slice(-32);
    const value=new URL(url), page=new URL(chrome.runtime.getURL('blocked.html'));
    return value.protocol===page.protocol && value.host===page.host && value.pathname===page.pathname ? value.searchParams.get('key') || '' : null;
  } catch { return null; }
}
const restored = Promise.all([chrome.storage.session.get('blockedTabs'),chrome.storage.local.get('returnPages')]).then(([session,local]) => {
  savedBlocked=JSON.stringify(session.blockedTabs);
  blockedTabs=Object.fromEntries(Object.entries(session.blockedTabs || {}).filter(([,record])=>validRecord(record)));
  returnPages=Object.fromEntries(Object.entries(local.returnPages || {}).filter(([token,record])=>validRecord(record) && token===record.token));
  savedReturns=JSON.stringify(returnPages);
});
let saving=Promise.resolve();
function saveBlocked() { saving=saving.catch(()=>{}).then(persistBlocked); return saving; }
async function persistBlocked() {
  const sessionState=JSON.stringify(blockedTabs);
  if(sessionState!==savedBlocked){
    await chrome.storage.session.set({blockedTabs});
    savedBlocked=sessionState;
  }
  for (const record of Object.values(blockedTabs)) {
    if (!validRecord(record)) continue;
    const old=returnPages[record.token];
    if (!old || old.url!==record.url || Date.now()-(old.savedAt || 0)>86400000)
      returnPages[record.token]={host:record.host,url:record.url,token:record.token,savedAt:Date.now()};
  }
  // Bound stale closed-window recovery records while retaining all live tabs.
  const live=new Set(Object.values(blockedTabs).map(record=>record.token));
  const stale=Object.entries(returnPages).filter(([token])=>!live.has(token)).sort((a,b)=>(b[1].savedAt||0)-(a[1].savedAt||0));
  for (const [token] of stale.slice(Math.max(0,1024-live.size))) delete returnPages[token];
  const signature=JSON.stringify(returnPages);
  if (signature!==savedReturns) { await chrome.storage.local.set({returnPages}); savedReturns=signature; }
}
async function recoverTabs() {
  const tabs=await chrome.tabs.query({}), open=new Set(tabs.map(tab=>String(tab.id)));
  for(const [id,pending] of navigating)if(!open.has(String(id)) || Date.now()-pending.at>30000)navigating.delete(id);
  for (const id of Object.keys(blockedTabs)) if (!open.has(id)) delete blockedTabs[id];
  for (const tab of tabs) {
    if (tab.incognito) { delete blockedTabs[tab.id]; continue; }
    const key=blockKey(tab.url);
    if (key) {
      const record=returnPages[key];
      if (validRecord(record)) blockedTabs[tab.id]={host:record.host,url:record.url,token:record.token};
      else if (blockedTabs[tab.id]?.token!==key) delete blockedTabs[tab.id];
    } else if (key===null) {
      const record=blockedTabs[tab.id];
      if (record && publicHost(tab)!==record.host && !atRedirectDestination(record,tab.url)) delete blockedTabs[tab.id];
    }
  }
  await saveBlocked(); return tabs;
}
async function changeTab(id, url) {
  // A tab can close or move after tabs.get succeeds. This is local to that
  // tab, not evidence that the desktop connection or other rules failed.
  try {
    if(url===undefined) await chrome.tabs.remove(id);
    else await chrome.tabs.update(id,{url});
    return true;
  } catch { return false; }
}
async function restoreReleasedTabs() {
  for (const tab of await recoverTabs()) {
    const record=blockedTabs[tab.id];
    if (navigationWork.has(tab.id) || navigating.has(tab.id) || blockKey(tab.url)===null || !validRecord(record) || tab.incognito || tabDecision(tab.id,record.host,record.token).kind) continue;
    const current=await chrome.tabs.get(tab.id).catch(()=>null);
    if (current && !current.incognito && current.url===tab.url) await changeTab(tab.id,record.url);
  }
}
function grantTabs() { return Object.entries(blockedTabs).map(([id, r]) => ({tabId: Number(id), host: r.host, token: r.token})); }
function redirectGrants() { return Object.entries(blockedTabs).filter(([,r]) => r.redirect_url)
  .map(([id,r]) => ({tabId:Number(id),host:r.host,token:r.token,url:r.redirect_url})); }
function atRedirectDestination(record, url) {
  if (!record || typeof record.redirect_url !== 'string' || !url) return false;
  if (record.redirect_url==='') {
    try {
      const value=new URL(url);
      return value.protocol==='about:' && value.pathname==='newtab' ||
        ['chrome:','brave:','edge:'].includes(value.protocol) && ['newtab','new-tab-page'].includes(value.hostname);
    } catch { return false; }
  }
  try { return new URL(url).href === new URL(record.redirect_url).href; } catch { return false; }
}
function isRedirectLanding(record, url) {
  if (!atRedirectDestination(record,url)) return false;
  return !!redirectTarget({host:record.host,token:record.token,url:record.redirect_url},policy);
}

let choiceAccess=null;
function tabDecision(tabId,host,token='') {
  return siteDecision(host, choiceAccess?.tabId===tabId && choiceAccess.host===host
    ? choicePolicy(policy,choiceAccess.keys,host) : policy,token);
}
function blockedHost(tab) {
  const record=tab && blockedTabs[tab.id];
  return tab && !tab.incognito && blockKey(tab.url)!==null && validRecord(record) ? record.host : '';
}
function sameCover(tab,id,record) {
  if (!tab || tab.id!==id || tab.incognito || navigating.has(id) || blockedTabs[id]?.token!==record.token) return false;
  const key=blockKey(tab.url);
  return key==='' || key===record.token;
}
let policyWrites=Promise.resolve();
function setPolicy(next) {
  policy = next;
  leaseUntil = Date.now() + Math.max(0, next.lease_seconds || next.remaining || 0) * 1000;
  // Only one Chromium session-rule replacement may be in flight. A purpose
  // answer and the next observation can both request a policy update.
  const write=policyWrites.catch(()=>{}).then(async()=>{
    const rules = focusRules({...policy, tabGrants: grantTabs(), redirectGrants: redirectGrants(), choiceGrants:choiceAccess?[choiceAccess]:[]});
    const key = JSON.stringify(rules);
    if (key === signature) return;
    const old = await chrome.declarativeNetRequest.getSessionRules();
    await chrome.declarativeNetRequest.updateSessionRules({removeRuleIds: old.map(r => r.id), addRules: rules});
    signature = key;
  });
  policyWrites=write;
  return write;
}

function purposeOnly(host,policy,token='') {
  const covers=choiceCoverKeys(host,policy);
  return covers.length && !siteDecision(host,choicePolicy(policy,covers,host),token).kind ? covers : [];
}

async function grantChoiceAccess(tab,host,token,keys) {
  const current=await activeTab();
  if (current?.id!==tab.id || current.url!==tab.url || current.incognito) return false;
  const covers=purposeOnly(host,policy,token);
  if (!covers.length || !covers.every(k=>keys.includes(k))) return false;
  choiceAccess={tabId:tab.id,host,token,keys};
  await setPolicy(policy);
  return !tabDecision(tab.id,host,token).kind && choiceAccess?.tabId===tab.id;
}

async function activeTab() {
  const win = await chrome.windows.getLastFocused();
  if (!win || !win.focused) return null;
  const tabs = await chrome.tabs.query({active: true, windowId: win.id});
  return tabs[0] || null;
}

function publicHost(tab) {
  if (!tab || tab.incognito) return '';
  return SiteIdentity.key(tab.url || '');
}
function trackedHost(tab) {
  const host=publicHost(tab);
  return SiteIdentity.local(host) && !(policy.local_sites || []).includes(host)?'':host;
}

async function applyPolicyTabs(tab) {
  // Include matching background media tabs; re-read before each mutation.
  for (const candidate of await chrome.tabs.query({})) {
    if (navigationWork.has(candidate.id) || navigating.has(candidate.id)) continue;
    const recordBefore = blockedTabs[candidate.id];
    if (isRedirectLanding(recordBefore,candidate.url)) continue;
    const blockedPage = blockKey(candidate.url)!==null;
    const fromRedirect=atRedirectDestination(recordBefore,candidate.url) &&
      !!siteDecision(recordBefore.host,policy,recordBefore.token).kind;
    const host = fromRedirect ? recordBefore.host : trackedHost(candidate) || (blockedPage ? recordBefore?.host : '');
    if (!host || candidate.incognito) continue;
    let record = recordBefore;
    if (!record || record.host !== host) record = {host, url: candidate.url, token: crypto.randomUUID().replaceAll('-', '')};
    const decision = tabDecision(candidate.id,host,record.token);
    if (!decision.kind) continue;
    // A confirmed in-page question is itself the cover for this document.
    // If injection failed or another rule also blocks it, use the usual block.
    if (!blockedPage && !fromRedirect && websiteChoices.pending?.tabId===candidate.id &&
        websiteChoices.pending.url===candidate.url && websiteChoices.showing.get(candidate.id)===host &&
        purposeOnly(host,policy,record.token).length) continue;
    if (blockedPage && decision.kind !== 'close' && decision.kind !== 'redirect') {
      if (candidate.url.startsWith('http://127.0.0.1:') && validRecord(record)) {
        const current=await chrome.tabs.get(candidate.id).catch(()=>null);
        if (current && current.url===candidate.url && !current.incognito)
          await changeTab(current.id,chrome.runtime.getURL('blocked.html')+'?key='+record.token);
      }
      continue;
    }
    const current = await chrome.tabs.get(candidate.id).catch(() => null);
    if (!current || current.url !== candidate.url || current.incognito) continue;
    if (!blockedPage && !fromRedirect) record.url=current.url;
    let target='';
    if (decision.kind === 'redirect') {
      target=redirectTarget({host:record.host,token:record.token,url:decision.redirect_url},policy);
      if (target) record.redirect_url=decision.redirect_url;
      else delete record.redirect_url;
    } else delete record.redirect_url;
    blockedTabs[current.id] = record; await saveBlocked();
    if (decision.kind === 'close') await changeTab(current.id);
    else if (target) {
      await setPolicy(policy);
      if (await changeTab(current.id,target) && current.id === tab?.id) rerun = true;
    } else if (!blockedPage) await changeTab(current.id,chrome.runtime.getURL('blocked.html')+'?key='+record.token);
  }
  await restoreReleasedTabs();
}

async function sync() {
  if (busy) { rerun = true; return; }
  busy = true;
  clearTimeout(timer);
  try {
    await restored;
    await websiteChoices.load();
    await recoverTabs();
    const {pairing, browser = 'brave'} = await chrome.storage.local.get(['pairing', 'browser']);
    await continuity.load(pairing,browser);
    if (!pairing) {
      mediaPlaying=false;
      await setPolicy({active: false, tracking: true, allow: [], block: [], mode: 'blocklist'});
      await restoreReleasedTabs();
      await websiteChoices.sync(null,'',policy,pairing,browser);
      return;
    }
    const observationEpoch=activityEpoch;
    const tab = await activeTab();
    const observedAt=Date.now()/1000;
    const host = trackedHost(tab);
    const gateHost=host || blockedHost(tab);
    if(choiceAccess && (choiceAccess.tabId!==tab?.id || choiceAccess.host!==gateHost))choiceAccess=null;
    const landing=tab && blockedTabs[tab.id];
    const redirectBudget=isRedirectLanding(landing,tab?.url) ? siteDecision(landing.host,policy,landing.token).redirect_key : '';
    // A full journal must still be able to reconnect and drain its durable
    // records. sample rolls back unsaved mutations before this recovery path.
    const choosing=!!host && websiteChoices.showing.get(tab?.id)===host;
    const visit=host && websiteChoices.visit?.key===browser+':'+host ? websiteChoices.visit : null;
    try {await continuity.sample(choosing?null:tab,choosing?'':host,choosing?'':redirectBudget || '',!choosing && visit?.unmetered || []);}
    catch {continuity.error='Browser storage is full. Reconnect the desktop application.';}
    const audibleTabs=policy.tracking && policy.background_media_sites?.length ? await chrome.tabs.query({audible:true}) : [];
    const media=BackgroundMediaTabs.select(audibleTabs.filter(tab=>websiteChoices.showing.get(tab.id)!==publicHost(tab)),policy.background_media_sites)
      .map(item=>{
        const record=blockedTabs[item.tabId],tab=audibleTabs.find(tab=>tab.id===item.tabId);
        const redirect=isRedirectLanding(record,tab?.url) ? siteDecision(record.host,policy,record.token).redirect_key : '';
        return {domain:item.domain,redirect_budget:redirect || ''};
      });
    mediaPlaying=media.length>0;
    // Persistence and journal work may outlive the active tab/window. A queued
    // event schedules a fresh pass; never publish its superseded observation.
    if (observationEpoch!==activityEpoch) { rerun=true; return; }
    const response = await fetch(`http://127.0.0.1:${pairing.port}/activity`, {
      method: 'POST', cache: 'no-store', signal: AbortSignal.timeout(3000),
      headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + pairing.token},
      body: JSON.stringify({browser, media, observed_at:observedAt, restriction_version: 1, choice_version:1, local_version:1, domain: policy.tracking ? host : '', focused: !!tab, private: !!tab?.incognito,
        ...(reportsChoiceCover && choosing ? {choice_covered:true} : {}),
        ...(reportsChoiceTime && policy.tracking && visit && !tab?.incognito ? {choice_visit:visit.token} : {}),
        idle: braveNewTab(tab, browser), redirect_budget: policy.tracking ? redirectBudget || '' : ''})
    });
    if ([401,403].includes(response.status)) {continuity.model.value.snapshot=null;await continuity.save();}
    if (!response.ok) throw new Error('Connection unavailable');
    const next=await response.json();
    if(choosing && !reportsChoiceCover && next.choice_cover_version===1)rerun=true;
    reportsChoiceCover=next.choice_cover_version===1;
    reportsChoiceTime=next.choice_time_version===1;
    if(next.continuity_version===1) await continuity.exchange(pairing,reportsChoiceTime);
    const selected=next.continuity_version===1 && continuity.model.value.snapshot ?
      (continuity.connected ? continuity.policy || next : offlinePolicy(continuity.model.value.snapshot)) : next;
    await setPolicy(selected);
    if(host!==trackedHost(tab))rerun=true;
    if (redirectBudget && !isRedirectLanding(landing,tab?.url)) rerun = true;
    // Resolve the purpose on the real active document before applying a
    // positive time cover; using the pre-fetch tab can restart a visit during
    // the navigation that released it.
    const current=await activeTab(), currentHost=trackedHost(current);
    if(blockedHost(current)) {
      if(websiteChoices.visit?.key!==browser+':'+blockedHost(current))await websiteChoices.sync(null,'',selected,pairing,browser);
    } else await websiteChoices.sync(current,currentHost,selected,pairing,browser);
    await applyPolicyTabs(current);
    if(choosing!==(!!host && websiteChoices.showing.get(tab?.id)===host))rerun=true;
    await chrome.storage.session.set({connected: next.continuity_version===1 ? continuity.connected : true, lastContact: Date.now()});
    await saving;
    await checkLocalExtensionUpdate(next.extension_version);
  } catch (error) {
    mediaPlaying=false;
    if(/storage|quota/i.test(error?.message || '')) continuity.error='Browser storage is full. Reconnect the desktop application.';
    const fallback=await continuity.offline().catch(()=>continuity.model?.value.snapshot ? offlinePolicy(continuity.model.value.snapshot) : null);
    choiceAccess=null;
    await setPolicy(fallback || {active: false, tracking: true, allow: [], block: [], mode: 'blocklist'});
    await applyPolicyTabs(null);
    const tab=await activeTab();
    const {pairing,browser='brave'}=await chrome.storage.local.get(['pairing','browser']);
    await websiteChoices.sync(tab,trackedHost(tab),policy,pairing,browser);
    await chrome.storage.session.set({connected: false});
  } finally {
    busy = false;
    if (continuity.connected && (policy.active || (policy.restrictions || []).length) && Date.now() >= leaseUntil)
      await setPolicy({...policy, active: false, restrictions: []});
    timer = setTimeout(sync, mediaPlaying ? 1000 : websiteChoices.pending || policy.active || (policy.restrictions || []).length || continuity.model?.value.snapshot?.focus.running ? 2000 : 10000);
    if (rerun) { rerun = false; clearTimeout(timer); timer = setTimeout(sync, 0); }
  }
}
chrome.tabs.onActivated.addListener(activityChanged);
chrome.tabs.onUpdated.addListener((id, change, tab) => {
  if (tab.active && (change.url || change.status === 'complete')) activityChanged();
  else if (policy.background_media_sites?.length && ('audible' in change || 'mutedInfo' in change)) sync();
});
chrome.tabs.onRemoved.addListener(async (id,info) => {
  activityEpoch++;
  await restored;
  navigating.delete(id);
  await websiteChoices.forget(id);
  const record=blockedTabs[id]; delete blockedTabs[id];
  if (record && !info?.isWindowClosing && !Object.values(blockedTabs).some(other=>other.token===record.token)) delete returnPages[record.token];
  await saveBlocked(); sync();
});
chrome.windows.onFocusChanged.addListener(activityChanged);
chrome.idle?.onStateChanged.addListener(sync);
chrome.storage.onChanged.addListener((changes, area) => { if (area === 'local' && (changes.pairing || changes.browser)) sync(); });
chrome.alarms.onAlarm.addListener(sync);
chrome.runtime.onStartup.addListener(sync);
chrome.runtime.onInstalled.addListener(() => { chrome.alarms.create('connection', {periodInMinutes: 0.5}); sync(); });
chrome.action.onClicked.addListener(() => chrome.runtime.openOptionsPage());
function rememberNavigation(tabId,url,force=false) {
  const host=publicHost({url});
  if (!host) return;
  const previous=blockedTabs[tabId];
  if (isRedirectLanding(previous,url)) return;
  const old=navigating.get(tabId);
  const token=old?.record?.host===host ? old.record.token : previous?.host===host ? previous.token :
    crypto.randomUUID().replaceAll('-', '');
  const record=force || tabDecision(tabId,host,token).kind ? {host,url,token} : null;
  navigating.set(tabId,{record,at:Date.now()});
}

chrome.webNavigation.onBeforeNavigate.addListener(async details => {
  if (details.frameId !== 0 || !publicHost({url:details.url})) return;
  await journalNavigation(details.tabId,async()=>{
    const tab=await chrome.tabs.get(details.tabId).catch(()=>null);
    if (tab && !tab.incognito) rememberNavigation(details.tabId,details.url);
  });
});

// Chromium reports only the initial URL via webNavigation.onBeforeNavigate.
// Track main-frame redirect hops locally, never subresources or frame URLs.
chrome.webRequest?.onBeforeRedirect.addListener(async details => {
  if (details.tabId<0 || details.frameId!==0) return;
  await journalNavigation(details.tabId,async()=>{
    const tab=await chrome.tabs.get(details.tabId).catch(()=>null);
    if (!tab || tab.incognito) return;
    if (blockKey(details.redirectUrl)==='') rememberNavigation(details.tabId,details.url,true);
    else if (publicHost({url:details.redirectUrl})) rememberNavigation(details.tabId,details.redirectUrl);
  });
},{urls:['http://*/*','https://*/*'],types:['main_frame']});

chrome.webNavigation.onCommitted?.addListener(async details=>{
  if(details.frameId!==0)return;
  await journalNavigation(details.tabId,async()=>{
    const id=details.tabId,key=blockKey(details.url),next=navigating.get(id);
    navigating.delete(id);
    if(key==='' && validRecord(next?.record)) blockedTabs[id]=next.record;
    else if(key===null && blockedTabs[id] &&
        publicHost({url:details.url})!==blockedTabs[id].host &&
        !atRedirectDestination(blockedTabs[id],details.url)) delete blockedTabs[id];
    await saveBlocked();
  });
});
chrome.webNavigation.onErrorOccurred?.addListener(details=>{
  if(details.frameId!==0)return;
  const pending=navigating.get(details.tabId);
  // Chromium can report the original request aborted immediately before its
  // block page commits. Leave a short window for that commit to bind the record.
  if(pending)setTimeout(()=>{if(navigating.get(details.tabId)===pending){
    navigating.delete(details.tabId);sync();
  }},3000);
});
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (sender.id !== chrome.runtime.id || !sender.tab ||
      blockKey(sender.url)===null) return;
  (async () => {
    await restored;
    await navigationWork.get(sender.tab.id);
    await recoverTabs();
    const record = blockedTabs[sender.tab.id];
    const key = new URL(sender.url).searchParams.get('key');
    if (!record || navigating.has(sender.tab.id) || key && key !== record.token)
      return {ok: false, language: policy.language || 'en', minutes: 0};
    const decision = tabDecision(sender.tab.id,record.host,record.token);
    const language=policy.language || 'en';
    if (message.action === 'status' || message.action==='choice.blocked.accept') {
      const covered=purposeOnly(record.host,policy,record.token);
      const current=await activeTab();
      if(covered.length && sender.frameId===0 && sameCover(current,sender.tab.id,record)) {
        const {pairing,browser='brave'}=await chrome.storage.local.get(['pairing','browser']);
        if(pairing) {
          const result=await websiteChoices.blocked(current,record,browser,pairing,message).catch(()=>null);
          const still=await activeTab();
          if(result && sameCover(still,current.id,record) && !result.blocked) {
            if(result.choice && message.action==='status')return {...decision,ok:true,language,key:record.token,choice:result.choice};
            if(!result.choice && await grantChoiceAccess(still,record.host,record.token,result.access || result.unmetered || [])) {
              await restoreReleasedTabs();
              return {ok:true,language,returning:true};
            }
            if(message.action!=='status')return {ok:!!result.accepted};
          }
        }
      }
      if(message.action==='status')return {...decision,ok:true,language,key:record.token};
      return {ok:false};
    }
    if (message.action === 'extend' && decision.minutes > 0) {
      if(!continuity.connected && continuity.model?.value.snapshot) {
        if(!await continuity.extend(record.host,record.token)) return {ok:false};
        await setPolicy(offlinePolicy(continuity.model.value.snapshot));await applyPolicyTabs(null);
      } else {
      const {pairing} = await chrome.storage.local.get('pairing');
      const response = await fetch(`http://127.0.0.1:${pairing.port}/restriction-extension`, {
        method: 'POST', cache: 'no-store', signal: AbortSignal.timeout(4000),
        headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + pairing.token},
        body: JSON.stringify({domain: record.host, token: record.token})});
      const result = await response.json();
      if (!result.ok) return {ok: false};
      const timeout = Date.now() + 4000;
      while (busy && Date.now() < timeout) await new Promise(resolve => setTimeout(resolve, 50));
      if (busy) return {ok: false};
      await sync();
      }
    }
    if (message.action === 'return' || message.action === 'extend') {
      if(navigating.has(sender.tab.id) || blockedTabs[sender.tab.id]?.token!==record.token)return {ok:false};
      const current = await chrome.tabs.get(sender.tab.id);
      const destination = new URL(record.url);
      if (!siteDecision(record.host, policy, record.token).kind && current.url === record.url) return {ok:true};
      if (!siteDecision(record.host, policy, record.token).kind && sameCover(current,sender.tab.id,record) &&
          ['http:', 'https:'].includes(destination.protocol) && !destination.username && !destination.password &&
          destination.hostname === record.host) {
        await chrome.tabs.update(sender.tab.id, {url: record.url}); return {ok: true};
      }
    }
    return {ok: false};
  })().then(sendResponse, () => sendResponse({ok: false}));
  return true;
});
chrome.runtime.onMessage.addListener((message,sender,sendResponse)=>{
  if(message.action!=='choice.accept' || sender.id!==chrome.runtime.id) return;
  (async()=>{
    const {pairing}=await chrome.storage.local.get('pairing');
    const result=await websiteChoices.choose(message,sender,pairing);
    if(result.ok) activityChanged();
    return result;
  })().then(sendResponse,()=>sendResponse({ok:false}));
  return true;
});
chrome.runtime.onMessage.addListener((message,sender,sendResponse)=>{
  if(message.action!=='continuity.control' || sender.id!==chrome.runtime.id ||
      !['/panel.html','/popup.html'].includes(new URL(sender.url || chrome.runtime.getURL('/')).pathname)) return;
  (async()=>{
    const deadline=Date.now()+4000;
    while(busy && Date.now()<deadline) await new Promise(resolve=>setTimeout(resolve,25));
    if(busy || continuity.connected) return {ok:false};
    busy=true;
    try {return await continuity.control(message.command);}
    finally {busy=false;}
  })().then(sendResponse,()=>sendResponse({ok:false}));
  return true;
});
sync();

// Clear legacy toolbar labels once, including unpaired and offline starts.
chrome.action.setBadgeText({text: ''});
