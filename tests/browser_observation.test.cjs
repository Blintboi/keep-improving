const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');

function fixture(){
  const events={},state={tab:{id:1,windowId:1,active:true,incognito:false,url:'https://facebook.example/'},sent:[],timers:[],sample:null};
  const event=name=>events[name]={listeners:[],addListener(fn){this.listeners.push(fn);},emit(...args){for(const fn of this.listeners)fn(...args);}};
  const storage={get:async key=>Array.isArray(key)?{pairing:{port:1234,token:'fixture'},browser:'brave'}:{},set:async value=>{if(Object.hasOwn(value,"connected"))state.connected=value.connected;}};
  const chrome={storage:{local:storage,session:storage,onChanged:event('storage')},
    tabs:{query:async opts=>opts.active?(state.tab?[state.tab]:[]):(state.tabs || (state.tab?[state.tab]:[])),get:async id=>state.tabs?.find(tab=>tab.id===id) || state.tab,update:async(id,change)=>state.update?.(id,change),onActivated:event('activated'),onUpdated:event('updated'),onRemoved:event('removed')},
    windows:{getLastFocused:async()=>({id:1,focused:!!state.tab}),onFocusChanged:event('focused')},
    runtime:{id:'fixture',getURL:p=>'chrome-extension://fixture/'+p,onStartup:event('startup'),onInstalled:event('installed'),onMessage:event('message')},
    idle:{onStateChanged:event('idle')},alarms:{onAlarm:event('alarm')},action:{onClicked:event('clicked'),setBadgeText(){}},webNavigation:{onBeforeNavigate:event('navigate')},
    declarativeNetRequest:{getSessionRules:async()=>[],updateSessionRules:async()=>{}}};
  class Continuity{constructor(){this.model={value:{snapshot:null}};this.connected=false;}async load(){}async sample(tab,host){state.sampled={tab:tab?.id,host};await state.sample?.();}async offline(){state.fellBack=true;return null;}}
  class Choices{constructor(){state.showing=this.showing=new Map();this.pending=false;}async load(){}async sync(){}async forget(){}}
  const context=vm.createContext({chrome,URL,Date,Map,Promise,JSON,console,AbortSignal,crypto:require('node:crypto'),importScripts(){},BackgroundMediaTabs:{select:()=>[]},
    BrowserContinuityWorker:Continuity,WebsiteChoices:Choices,SiteIdentity:{key:url=>{try{return new URL(url).hostname;}catch{return '';}},local:()=>false},
    siteDecision:(host,policy)=>({kind:policy.restrictions?.length && host.endsWith('.example')?'cover':''}),focusRules:()=>[],braveNewTab:()=>false,checkLocalExtensionUpdate:async()=>{},
    setTimeout(fn,delay){state.timers.push(delay);return state.timers.length;},clearTimeout(){},
    fetch:async(url,options)=>{state.sent.push(JSON.parse(options.body));return {ok:true,status:200,json:async()=>({choice_cover_version:1,active:false,tracking:true,mode:'blocklist',allow:[],block:[],restrictions:state.restrictions || []})};}});
  // Start each pass explicitly; no persistent timer or real browser is used.
  const source=fs.readFileSync('gametime/browser_extension/background.js','utf8').replace(/\nsync\(\);\s*\n/,'\n');
  vm.runInContext(source,context);
  return {state,events,run:()=>vm.runInContext('sync()',context)};
}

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
