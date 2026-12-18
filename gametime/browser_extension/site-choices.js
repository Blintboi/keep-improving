/* Active-tab visits and authenticated desktop choices. No page URLs leave the extension. */
class WebsiteChoices {
  constructor() { this.visit=null; this.loading=null; this.pending=null; this.showing=new Map(); this.cleaned=new Set(); this.queue=Promise.resolve(); }
  load() {
    if(!this.loading)this.loading=Promise.all([
      chrome.storage.session.get('websiteChoiceVisit'),chrome.storage.session.get('websiteChoiceShowing')
    ]).then(([visit,showing])=>{
      this.visit=visit.websiteChoiceVisit || null;this.showing=new Map(showing.websiteChoiceShowing || []);
    }).catch(error=>{this.loading=null;throw error;});
    return this.loading;
  }
  run(action) {
    const result=this.queue.then(action);
    this.queue=result.catch(()=>{});
    return result;
  }
  async call(pairing,action,data) {
    const response=await fetch(`http://127.0.0.1:${pairing.port}/control`,{method:'POST',cache:'no-store',signal:AbortSignal.timeout(4000),
      headers:{'Content-Type':'application/json','Authorization':'Bearer '+pairing.token},body:JSON.stringify({action,data})});
    if(!response.ok) throw Error('Choice connection unavailable');
    const reply=await response.json();if(!reply.ok) throw Error('Choice unavailable');return reply.result;
  }
  async send(tabId,value) {
    const message={action:'choice.overlay',value};
    try {return await chrome.tabs.sendMessage(tabId,message,{frameId:0});}
    catch {
      if(!value) {
        // An extension upgrade invalidates old listeners, but its owned DOM
        // surface may remain. Remove only that surface, without page navigation.
        await chrome.scripting.executeScript({target:{tabId},func:()=>document.getElementById('keep-improving-opening-choice')?.remove()});
        return;
      }
      await chrome.scripting.executeScript({target:{tabId},files:['site-choice-overlay.js']});
      return chrome.tabs.sendMessage(tabId,message,{frameId:0});
    }
  }
  rule(host,policy) {
    return host && (policy.choice_rules || []).find(r=>r.all || r.domains.some(h=>SiteIdentity.budgetMatches(host,h,policy.site_boundaries)));
  }
  async hide(tabId,force=false) {
    if(!this.showing.has(tabId) && (!force || this.cleaned.has(tabId)))return;
    await this.send(tabId,null).catch(()=>{});this.showing.delete(tabId);this.cleaned.add(tabId);
    await chrome.storage.session.set({websiteChoiceShowing:[...this.showing]});
  }
  forget(tabId) {
    return this.run(async()=>{
      await this.load();
      this.cleaned.delete(tabId);
      if(this.pending?.tabId===tabId)this.pending=null;
      if(this.showing.delete(tabId))await chrome.storage.session.set({websiteChoiceShowing:[...this.showing]});
    });
  }
  async defer(tabId) {
    // A transport failure must never take the current page away. Reconnection
    // may retry silently, but only a later visit can ask another opening question.
    if(this.visit) {this.visit.deferred=true;await chrome.storage.session.set({websiteChoiceVisit:this.visit});}
    this.pending=null;
    for(const tabId of [...this.showing.keys()]) await this.hide(tabId);
    if(tabId!=null)await this.hide(tabId,true);
  }
  async setUnmetered(result) {
    const keys=result.unmetered || [];
    if(typeof choiceAccess!=='undefined' && choiceAccess && !choiceAccess.keys.every(k=>(result.access || keys).includes(k))) {
      choiceAccess=null;await setPolicy(policy);rerun=true;
    }
    if(JSON.stringify(this.visit.unmetered || [])===JSON.stringify(keys))return;
    this.visit.unmetered=keys;
    await chrome.storage.session.set({websiteChoiceVisit:this.visit});
  }
  sync(tab,host,policy,pairing,browser) {
    return this.run(()=>this.refresh(tab,host,policy,pairing,browser));
  }
  async refresh(tab,host,policy,pairing,browser) {
    await this.load();
    // A parked document stays covered when another tab, extension popup or
    // application takes focus. Only a removed rule or this tab's own release
    // may dismiss its question; foreground visit accounting stays separate.
    for(const [tabId,coveredHost] of this.showing) if(!this.rule(coveredHost,policy) || this.rule(coveredHost,policy).requires_desktop)await this.hide(tabId);
    // Like desktop site sessions, tabs on the same domain share the current
    // uninterrupted visit; a different domain or application ends it.
    const key=tab && host && !tab.incognito ? `${browser}:${host}` : '';
    if((this.visit?.key || '')!==key) {
      this.visit=key?{key,token:crypto.randomUUID().replaceAll('-','')}:null;
      await chrome.storage.session.set({websiteChoiceVisit:this.visit});
    }
    const relevant=key && this.rule(host,policy);
    const regular=host && tabDecision(tab?.id,host,blockedTabs[tab?.id]?.token || '').kind;
    this.pending=null;
    const eligible=regular && purposeOnly(host,policy,blockedTabs[tab?.id]?.token || '').length;
    if(!relevant || regular && !eligible) {if(tab)await this.hide(tab.id);return;}
    if(relevant.requires_desktop) {await this.defer(tab.id);return;}
    if(this.visit.deferred) {await this.hide(tab.id,true);return;}
    const data={browser,domain:host,visit:this.visit.token};
    let result;
    try {result=await this.call(pairing,'choices.status',data);}
    catch {await this.defer(tab.id);return;}
    if(!result || !Object.hasOwn(result,'choice')) {await this.defer(tab.id);return;}
    const current=await activeTab();
    if(!current || current.id!==tab.id || current.url!==tab.url) return;
    await this.setUnmetered(result);
    if(!result.choice) {
      if(eligible && !result.blocked)
        await grantChoiceAccess(current,host,blockedTabs[tab.id]?.token || '',result.access || result.unmetered || []);
      await this.hide(tab.id,true);return;
    }
    const value={...result.choice,visit:this.visit.token,language:policy.language || 'en'};
    this.pending={tabId:tab.id,url:tab.url,host,data,value};
    // A content script caches unchanged renders; this also heals a full page navigation.
    // A closing/navigating tab or a protected document may reject injection.
    // That is local to this tab; it must never trigger global offline blocking.
    try {
      if(!(await this.send(tab.id,value))?.ok)throw Error('Purpose cover did not render');
    }
    catch {
      // A replacement document may not accept the overlay. Retry on sync,
      // counting its media normally until a content script displays the question.
      if(this.showing.delete(tab.id))await chrome.storage.session.set({websiteChoiceShowing:[...this.showing]});
      return;
    }
    this.cleaned.delete(tab.id);
    if(this.showing.get(tab.id)!==host){this.showing.set(tab.id,host);await chrome.storage.session.set({websiteChoiceShowing:[...this.showing]});}
  }
  blocked(tab,record,browser,pairing,message) {
    return this.run(async()=>{
      await this.load();
      const key=browser+':'+record.host;
      if(this.visit?.key!==key) {
        this.visit={key,token:crypto.randomUUID().replaceAll('-','')};
        await chrome.storage.session.set({websiteChoiceVisit:this.visit});
      }
      const data={browser,domain:record.host,visit:this.visit.token};
      const status=await this.call(pairing,'choices.status',data);
      let result=status;
      if(message.action==='choice.blocked.accept') {
        if(!status.choice || status.choice.budget!==message.budget || status.choice.step!==message.step ||
           message.visit!==this.visit.token)return {accepted:false};
        result=await this.call(pairing,'choices.choose',{...data,budget:message.budget,step:message.step,choice:message.choice});
      }
      await this.setUnmetered(result);
      return result.choice ? {...result,choice:{...result.choice,visit:this.visit.token}} : result;
    });
  }
  choose(message,sender,pairing) {
    return this.run(()=>this.accept(message,sender,pairing));
  }
  async accept(message,sender,pairing) {
    await this.load();
    let pending=this.pending;
    const tab=await activeTab();
    if(!tab || tab.incognito || sender.id!==chrome.runtime.id || sender.frameId!==0 ||
       sender.tab?.id!==tab.id || sender.tab.incognito || publicHost({url:sender.url})!==publicHost(tab))return {ok:false};
    // A suspended worker loses its in-memory prompt while the document keeps
    // displaying it. Recover only the saved, still-active visit and rule.
    if(!pending && pairing && this.visit && !this.visit.deferred && message.visit===this.visit.token){
      const host=publicHost(tab),browser=this.visit.key.split(':')[0];
      if(this.showing.get(tab.id)===host && this.visit.key===browser+':'+host){
        const data={browser,domain:host,visit:message.visit};
        let status;
        try {status=await this.call(pairing,'choices.status',data);}
        catch {await this.defer(tab.id);return {ok:false,offline:true};}
        if(!status?.choice){await this.hide(tab.id);return {ok:false};}
        const active=await activeTab();
        if(active?.id!==tab.id || publicHost(active)!==host)return {ok:false};
        pending=this.pending={tabId:tab.id,url:tab.url,host,data,value:{...status.choice,language:message.language || 'en'}};
      }
    }
    if(!pending || pending.value.offline || tab.id!==pending.tabId || publicHost(tab)!==pending.host || message.visit!==pending.data.visit ||
      message.budget!==pending.value.budget || message.step!==pending.value.step) return {ok:false};
    let result;
    try {result=await this.call(pairing,'choices.choose',{...pending.data,budget:message.budget,step:message.step,choice:message.choice});}
    catch {await this.defer(pending.tabId);return {ok:false,offline:true};}
    if(!result.accepted) return {ok:false};
    // Apply only if the response still belongs to the foreground visit.
    const current=await activeTab();
    if(current?.id===pending.tabId && publicHost(current)===pending.host) {
      await this.setUnmetered(result);
      if(result.choice) {
        const value={...result.choice,visit:pending.data.visit,language:pending.value.language};
        this.pending={...pending,value};await this.send(pending.tabId,value);
      } else {
        const token=blockedTabs[current.id]?.token || '';
        if(tabDecision(current.id,pending.host,token).kind &&
            !await grantChoiceAccess(current,pending.host,token,result.access || result.unmetered || []))return {ok:false};
        this.pending=null;await this.hide(pending.tabId);
      }
    }
    return {ok:true};
  }
}
