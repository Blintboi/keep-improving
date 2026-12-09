const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');

function fixture(){
  const events={},state={tab:{id:1,windowId:1,active:true,incognito:false,url:'https://facebook.example/'},sent:[],timers:[],sample:null};
  const event=name=>events[name]={listeners:[],addListener(fn){this.listeners.push(fn);},emit(...args){for(const fn of this.listeners)fn(...args);}};
  const storage={get:async key=>Array.isArray(key)?{pairing:{port:1234,token:'fixture'},browser:'brave'}:{},set:async value=>{if(Object.hasOwn(value,"connected"))state.connected=value.connected;}};
  const chrome={storage:{local:storage,session:storage,onChanged:event('storage')},
    tabs:{query:async opts=>opts.active?(state.tab?[state.tab]:[]):(state.tabs || (state.tab?[state.tab]:[])),get:async id=>state.tabs?.find(tab=>tab.id===id) || state.tab,update:async(id,change)=>state.update?.(id,change),onActivated:event('activated'),onUpdated:event('updated'),onRemoved:event('removed')},
    windows:{getLastFocused:async()=>({id:1,focused:!!state.tab}),onFocusChanged:event('focused')},
    runtime:{id:'fixture',getURL:p=>'chrome-extension://fixture/'+p,onStartup:event('startup'),onInstalled:event('installed'),onMessage:event('message')},
    idle:{onStateChanged:event('idle')},alarms:{onAlarm:event('alarm')},action:{onClicked:event('clicked'),setBadgeText(){}},webNavigation:{onBeforeNavigate:event('navigate'),onCommitted:event('commit'),onErrorOccurred:event('navigationError')},
    webRequest:{onBeforeRedirect:event('redirect')},
    declarativeNetRequest:{getSessionRules:async()=>state.getRules?.() || [],updateSessionRules:async value=>state.writeRules?.(value)}};
  class Continuity{constructor(){this.model={value:{snapshot:null}};this.connected=false;}async load(){}async sample(tab,host){state.sampled={tab:tab?.id,host};await state.sample?.();}async offline(){state.fellBack=true;return null;}}
  class Choices{constructor(){state.showing=this.showing=new Map();this.pending=false;}async load(){}async sync(){}async forget(){}}
  const context=vm.createContext({chrome,URL,Date,Map,Promise,JSON,console,AbortSignal,crypto:require('node:crypto'),importScripts(){},BackgroundMediaTabs:{select:()=>[]},
    BrowserContinuityWorker:Continuity,WebsiteChoices:Choices,SiteIdentity:{key:url=>{try{return new URL(url).hostname;}catch{return '';}},local:()=>false},
    siteDecision:(host,policy)=>({kind:policy.restrictions?.length && host.endsWith('.example')?'cover':''}),focusRules:policy=>state.rulesFor?.(policy) || [],braveNewTab:()=>false,checkLocalExtensionUpdate:async()=>{},
    setTimeout(fn,delay){state.timers.push(delay);return state.timers.length;},clearTimeout(){},
    fetch:async(url,options)=>{state.sent.push(JSON.parse(options.body));return {ok:true,status:200,json:async()=>({choice_cover_version:1,active:false,tracking:true,mode:'blocklist',allow:[],block:[],restrictions:state.restrictions || []})};}});
  // Start each pass explicitly; no persistent timer or real browser is used.
  const source=fs.readFileSync('gametime/browser_extension/background.js','utf8').replace(/\nsync\(\);\s*\n/,'\n');
  vm.runInContext(source,context);
  return {state,events,run:()=>vm.runInContext('sync()',context),evaluate:src=>vm.runInContext(src,context)};
}

test('unmetered choice permit cannot lift any other cover or leave its tab',()=>{
  const {focusRules,choicePolicy,siteDecision}=require('../gametime/browser_extension/policy.js');
  const cover={key:'usage',domains:['example.com'],kind:'cover',minutes:0,choice_cover:true};
  const policy={active:false,block:[],allow:[],mode:'blocklist',restrictions:[cover],
    choiceGrants:[{host:'example.com',tabId:12,token:'token',keys:['usage']}]};
  const allowances=p=>focusRules(p).filter(r=>r.action.type==='allow');
  assert.equal(allowances(policy).length,1);
  assert.deepEqual(allowances(policy)[0].condition.tabIds,[12]);
  assert.equal(siteDecision('example.com',policy).kind,'cover');
  assert.equal(siteDecision('example.com',choicePolicy(policy,['usage'])).kind,'');
  assert.equal(allowances({...policy,active:true,block:['example.com']}).length,0);
  assert.equal(allowances({...policy,restrictions:[cover,{...cover,key:'clock',choice_cover:false}]}).length,0);
  assert.equal(allowances({...policy,restrictions:[]}).length,0);
  assert.equal(allowances({...policy,restrictions:[{...cover,choice_cover:false}]}).length,0);
});

test('activity reports carry the observation time and keep the existing idle cadence',async()=>{
  const f=fixture(),before=Date.now()/1000;await f.run();assert.equal(f.state.sent.length,1);
  const r=f.state.sent[0];assert.equal(r.domain,'facebook.example');assert.ok(r.observed_at>=before&&r.observed_at<=Date.now()/1000);assert.equal(f.state.timers.at(-1),10000);
});
test('a tab switch during durable work discards the superseded report',async()=>{
  const f=fixture();f.state.sample=async()=>{f.state.sample=null;f.state.tab={...f.state.tab,id:2,url:'https://other.example/'};f.events.activated.emit({tabId:2});};
  await f.run();assert.equal(f.state.sent.length,0);assert.equal(f.state.timers.at(-1),0);
  await f.run();assert.equal(f.state.sent.length,1);assert.equal(f.state.sent[0].domain,'other.example');
});

test('a visible opening question pauses app and site time until the page is released',async()=>{
  const f=fixture();await f.run();const {id}=f.state.tab;
  f.state.showing.set(id,'facebook.example');await f.run();
  assert.equal(f.state.sent.at(-1).choice_covered,true);
  assert.deepEqual(f.state.sampled,{tab:undefined,host:''});
  assert.equal(f.state.sent.at(-1).domain,'facebook.example'); // Enforcement still sees the target.
  f.state.showing.delete(id);await f.run();
  assert.equal(f.state.sent.at(-1).choice_covered,undefined);
  assert.deepEqual(f.state.sampled,{tab:id,host:'facebook.example'});
});
test('losing browser focus during durable work cannot publish the old focused tab',async()=>{
  const f=fixture();f.state.sample=async()=>{f.state.sample=null;f.state.tab=null;f.events.focused.emit(-1);};
  await f.run();assert.equal(f.state.sent.length,0);await f.run();assert.equal(f.state.sent[0].focused,false);assert.equal(f.state.sent[0].domain,'');
});
test('navigation invalidates pending data; a genuine immediate return still publishes',async()=>{
  const f=fixture();f.state.sample=async()=>{f.state.sample=null;f.state.tab={...f.state.tab,url:'https://other.example/'};f.events.updated.emit(1,{url:f.state.tab.url},f.state.tab);};
  await f.run();assert.equal(f.state.sent.length,0);await f.run();
  f.state.tab={...f.state.tab,url:'https://facebook.example/'};await f.run();
  assert.deepEqual(f.state.sent.map(r=>r.domain),['other.example','facebook.example']);
});

test('closing a tab during restriction application does not disconnect the extension or skip other tabs',async()=>{
  const f=fixture(),second={...f.state.tab,id:2,url:'https://another.example/'};
  f.state.tabs=[f.state.tab,second];f.state.restrictions=[{}];
  const updates=[];
  f.state.update=async(id,change)=>{
    updates.push(id);
    if(id===1){
      f.state.tabs=[second];f.state.tab=second;
      throw new Error('No tab with id: 1.');
    }
    second.url=change.url;
  };
  await f.run();
  assert.equal(f.state.fellBack,undefined);
  assert.equal(f.state.connected,true);
  assert.deepEqual(updates,[1,2]);
  assert.match(second.url,/^chrome-extension:\/\/fixture\/blocked.html/);
});

test('a concurrent policy refresh cannot race the Chromium rule replacement',async()=>{
  const f=fixture(),writes=[];
  let release,entered;
  const firstWrite=new Promise(resolve=>entered=resolve);
  f.state.rulesFor=p=>[{id:p.version}];
  f.state.getRules=async()=>writes.at(-1)?.addRules || [];
  f.state.writeRules=async value=>{
    writes.push(value);
    if(writes.length===1){entered();await new Promise(resolve=>release=resolve);}
  };
  const old=f.evaluate('setPolicy({version:1})');
  await firstWrite;
  const current=f.evaluate('setPolicy({version:2})');
  try {
    await new Promise(resolve=>setImmediate(resolve));
    assert.equal(writes.length,1);
  } finally {release();}
  await Promise.all([old,current]);
  assert.deepEqual(JSON.parse(JSON.stringify(writes)),[
    {removeRuleIds:[],addRules:[{id:1}]},{removeRuleIds:[1],addRules:[{id:2}]}
  ]);
});

test('the previous document cannot erase a restricted link destination before commit',async()=>{
  const f=fixture();
  const cover='chrome-extension://fixture/blocked.html';
  await f.evaluate("setPolicy({restrictions:[{}]})");
  await f.events.navigate.listeners[0]({tabId:1,frameId:0,url:'https://second.example/destination'});
  await f.evaluate('recoverTabs()'); // Chromium still exposes the previous URL.
  assert.equal(await f.evaluate("navigating.get(1)?.record?.host"),'second.example');
  f.state.tab.url=cover;
  await f.events.commit.listeners[0]({tabId:1,frameId:0,url:cover});
  assert.equal(await f.evaluate("blockedTabs[1]?.url"),'https://second.example/destination');
  assert.equal(await f.evaluate('navigating.has(1)'),false);
  assert.equal(await f.evaluate("sameCover({id:1,url:'chrome-extension://fixture/blocked.html?key='+'a'.repeat(32)},1,blockedTabs[1])"),false);
});

test('a main-frame HTTP redirect replaces the first hop; an iframe never changes the cover',async()=>{
  const f=fixture(),cover='chrome-extension://fixture/blocked.html';
  await f.evaluate("setPolicy({restrictions:[{}]})");
  await f.events.navigate.listeners[0]({tabId:1,frameId:0,url:'https://first.example/start'});
  await f.events.redirect.listeners[0]({tabId:1,frameId:0,url:'https://first.example/start',redirectUrl:'https://second.example/landing'});
  await f.events.redirect.listeners[0]({tabId:1,frameId:1,url:'https://second.example/landing',redirectUrl:'https://wrong.example/'});
  f.state.tab.url=cover;
  await f.events.commit.listeners[0]({tabId:1,frameId:0,url:cover});
  assert.equal(await f.evaluate("blockedTabs[1]?.url"),'https://second.example/landing');
});
