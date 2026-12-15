const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto');
function fixture(storage={}){
  const state={tab:{id:1,url:'https://example.com/page',incognito:false},sent:[],calls:[]};
  const chrome={runtime:{id:'fixture'},storage:{session:{get:async key=>({[key]:storage[key]}),set:async value=>Object.assign(storage,value)}},
    tabs:{sendMessage:async(id,message)=>(state.sent.push({id,message}),{ok:true})},scripting:{executeScript:async()=>{throw Error('Unexpected injection');}}};
  const context=vm.createContext({chrome,crypto,URL,blockedTabs:{},activeTab:async()=>state.tab,publicHost:t=>t?.incognito?'':new URL(t.url).hostname,tabDecision:()=>({kind:''})});
  vm.runInContext(fs.readFileSync('gametime/browser_extension/sites.js','utf8'),context);
  vm.runInContext(fs.readFileSync('gametime/browser_extension/site-choices.js','utf8'),context);
  const gate=vm.runInContext('new WebsiteChoices()',context);
  gate.call=async(pairing,action,data)=>{state.calls.push({action,data});return {choice:{budget:'budget',step:'step',question:'Why?',options:[]}};};
  const policy={language:'en',choice_rules:[{domains:['example.com'],all:false}]};
  return {gate,state,storage,policy,chrome,async sync(){return gate.sync(state.tab,state.tab&&!state.tab.incognito?new URL(state.tab.url).hostname:'',policy,{},'brave');}};
}
test('same-domain tabs keep the visit; leaving and returning starts a new one',async()=>{
  const f=fixture();await f.sync();const first=f.gate.visit.token;
  f.state.tab={...f.state.tab,id:2,url:'https://example.com/other'};await f.sync();assert.equal(f.gate.visit.token,first);
  assert.ok(!f.state.sent.some(m=>m.message.value===null));
  assert.equal(f.gate.showing.size,2);
  f.state.tab=null;await f.sync();f.state.tab={id:2,url:'https://example.com/other'};await f.sync();assert.notEqual(f.gate.visit.token,first);
});

test('application, extension and unrelated tab switches keep every unanswered page covered',async()=>{
  const f=fixture();await f.sync();const count=f.state.sent.length,token=f.gate.visit.token;
  for(const tab of [null,{id:2,url:'chrome-extension://fixture/popup.html'},{id:3,url:'https://other.com/'},{id:4,url:'https://example.com/',incognito:true}]) {
    f.state.tab=tab;await f.sync();assert.equal(f.gate.pending,null);
    assert.equal(f.gate.showing.get(1),'example.com');assert.equal(f.state.sent.length,count);
  }
  f.state.tab={id:1,url:'https://example.com/page'};await f.sync();
  assert.notEqual(f.gate.visit.token,token);assert.ok(f.gate.pending);
});

test('accepting a choice releases only its tab and keeps another unanswered page covered',async()=>{
  const f=fixture();await f.sync();f.state.tab={id:2,url:'https://example.com/other'};await f.sync();
  const p=f.gate.pending;f.gate.call=async()=>({accepted:true,choice:null});
  const result=await f.gate.choose({visit:p.data.visit,budget:'budget',step:'step',choice:'answer'},
    {id:'fixture',frameId:0,tab:f.state.tab,url:f.state.tab.url},{});
  assert.equal(result.ok,true);assert.equal(f.gate.showing.has(2),false);assert.equal(f.gate.showing.has(1),true);
  assert.deepEqual(f.state.sent.filter(m=>m.message.value===null).map(m=>m.id),[2]);
});

test('worker restart while unfocused retains covers without requesting a choice',async()=>{
  const f=fixture();await f.sync();const again=fixture(f.storage);again.state.tab=null;await again.sync();
  assert.equal(again.gate.showing.get(1),'example.com');assert.equal(again.state.sent.length,0);assert.equal(again.state.calls.length,0);
});

test('focus lost during a status request cannot uncover the waiting page',async()=>{
  const f=fixture();await f.sync();f.gate.call=async()=>{f.state.tab=null;return {choice:null};};
  await f.sync();assert.equal(f.gate.showing.has(1),true);assert.ok(!f.state.sent.some(m=>m.message.value===null));
});

test('removing a rule releases its parked covers but retains other applicable covers',async()=>{
  const f=fixture();await f.sync();f.policy.choice_rules.push({domains:['other.com']});
  f.state.tab={id:2,url:'https://other.com/'};await f.sync();f.state.tab=null;
  f.policy.choice_rules.shift();await f.sync();
  assert.deepEqual(f.state.sent.filter(m=>m.message.value===null).map(m=>m.id),[1]);assert.equal(f.gate.showing.get(2),'other.com');
  await f.gate.hide(2);assert.equal(f.storage.websiteChoiceShowing.length,0);
});
test('worker restart retains visit and can dismiss its restored overlay',async()=>{
  const f=fixture();await f.sync();const again=fixture(f.storage);again.gate.call=async()=>({choice:null});await again.sync();
  assert.equal(again.gate.visit.token,f.gate.visit.token);assert.ok(again.state.sent.some(m=>m.id===1&&m.message.value===null));
});
test('private tabs never request a question and clear the previous visit',async()=>{
  const f=fixture();await f.sync();f.state.tab.incognito=true;await f.sync();assert.equal(f.state.calls.length,1);assert.equal(f.gate.visit,null);
});
test('a stale tab, visit or subframe cannot consume an allowance',async()=>{
  const f=fixture();await f.sync();const p=f.gate.pending;
  const message={visit:p.data.visit,budget:'budget',step:'step',choice:'answer'},sender={id:'fixture',frameId:0,tab:f.state.tab,url:f.state.tab.url};
  assert.equal((await f.gate.choose({...message,visit:'a'.repeat(32)},sender,{})).ok,false);
  assert.equal((await f.gate.choose(message,{...sender,frameId:1},{})).ok,false);
  f.state.tab={id:2,url:'https://elsewhere.com/'};assert.equal((await f.gate.choose(message,sender,{})).ok,false);
  assert.equal(f.state.calls.length,1);
});

test('failed choice requests leave the page visible and reconnect without interrupting the visit',async()=>{
  const f=fixture();f.gate.call=async()=>({choice:null});await f.sync();const token=f.gate.visit.token;
  f.gate.call=async()=>{throw Error('Control timeout');};await f.sync();
  assert.equal(f.gate.pending,null);assert.equal(f.gate.visit.token,token);assert.equal(f.gate.visit.deferred,true);
  assert.ok(f.state.sent.every(m=>m.message.value===null));
  f.gate.call=async()=>({choice:{question:'Must wait until a new visit'}});await f.sync();
  assert.equal(f.gate.pending,null);assert.equal(f.gate.visit.token,token);assert.ok(f.state.sent.every(m=>m.message.value===null));
});

test('offline fallback makes no choice request and survives a worker restart',async()=>{
  const f=fixture();f.policy.choice_rules[0].requires_desktop=true;await f.sync();
  assert.equal(f.state.calls.length,0);assert.equal(f.gate.pending,null);assert.ok(f.state.sent.every(m=>m.message.value===null));
  const again=fixture(f.storage);again.policy.choice_rules[0].requires_desktop=true;await again.sync();
  assert.equal(again.gate.visit.token,f.gate.visit.token);assert.equal(again.gate.pending,null);assert.equal(again.gate.visit.deferred,true);
  assert.equal((await again.gate.choose({}, {id:'fixture',frameId:0,tab:again.state.tab,url:again.state.tab.url},{})).ok,false);
  again.state.tab.incognito=true;await again.sync();assert.equal(again.gate.visit,null);assert.equal(again.gate.pending,null);
});

test('a document rejecting injection cannot turn a healthy policy into global offline mode',async()=>{
  const f=fixture();f.gate.send=async()=>{throw Error('Cannot access a protected document');};
  await assert.doesNotReject(f.sync());assert.ok(f.gate.pending);
});

test('a rejected overlay is retried without marking audible media as covered',async()=>{
  const f=fixture(),send=f.gate.send.bind(f.gate);
  f.gate.send=async()=>{throw Error('Document changed');};
  await f.sync();
  assert.equal(f.gate.showing.has(1),false);
  f.gate.send=send;await f.sync();
  assert.equal(f.gate.showing.get(1),'example.com');
});

test('status failure removes existing and parked covers and a new visit can ask again',async()=>{
  const f=fixture();await f.sync();f.state.tab={id:2,url:'https://example.com/two'};await f.sync();
  const call=f.gate.call;f.gate.call=async()=>{throw Error('offline');};await f.sync();
  assert.equal(f.gate.showing.size,0);assert.equal(f.gate.pending,null);
  assert.deepEqual(f.state.sent.filter(x=>x.message.value===null).map(x=>x.id),[1,2]);
  const again=fixture(f.storage);await again.sync();assert.equal(again.gate.pending,null);assert.equal(again.state.calls.length,0);
  again.state.tab=null;await again.sync();again.state.tab={id:1,url:'https://example.com/'};await again.sync();assert.ok(again.gate.pending);
});

test('lost save acknowledgement releases the page and does not retry consuming a choice',async()=>{
  const f=fixture();await f.sync();const p=f.gate.pending;let calls=0;
  f.gate.call=async()=>{calls++;throw Error('timeout');};
  const result=await f.gate.choose({visit:p.data.visit,budget:'budget',step:'step',choice:'answer'},{id:'fixture',frameId:0,tab:f.state.tab,url:f.state.tab.url},{});
  assert.equal(result.offline,true);assert.equal(f.gate.showing.size,0);await f.sync();await f.sync();assert.equal(calls,1);
});

test('old extension surfaces are cleaned once when the invalidated listener is gone',async()=>{
  const f=fixture();let cleanup=0;
  f.chrome.tabs.sendMessage=async()=>{throw Error('Old extension context');};
  f.chrome.scripting.executeScript=async request=>{assert.equal(request.target.tabId,1);assert.equal(typeof request.func,'function');cleanup++;};
  f.gate.call=async()=>({choice:null});await f.sync();await f.sync();await f.sync();assert.equal(cleanup,1);
});

test('click during a slow status refresh accepts once and removes the question',async()=>{
  const f=fixture();await f.sync();const p=f.gate.pending;
  let release,started,commits=0;
  const entered=new Promise(resolve=>started=resolve);
  f.gate.call=async(pairing,action)=>{
    if(action==='choices.choose'){commits++;return {accepted:true,choice:null};}
    started();await new Promise(resolve=>release=resolve);return {choice:p.value};
  };
  const refresh=f.sync();await entered;
  const click=f.gate.choose({visit:p.data.visit,budget:'budget',step:'step',choice:'answer'},
    {id:'fixture',frameId:0,tab:f.state.tab,url:f.state.tab.url},{});
  release();await refresh;
  assert.equal((await click).ok,true);assert.equal(commits,1);
  assert.equal(f.gate.pending,null);assert.equal(f.gate.showing.size,0);
});

test('a click wakes a suspended worker and consumes the visible choice only once',async()=>{
  const before=fixture();await before.sync();const p=before.gate.pending;
  const f=fixture(before.storage);
  f.gate.call=async(pairing,action,data)=>{
    f.state.calls.push({action,data});return action==='choices.status'?{choice:p.value}:{accepted:true,choice:null};
  };
  const msg={visit:p.data.visit,budget:'budget',step:'step',choice:'answer',language:'hu'};
  const sender={id:'fixture',frameId:0,tab:f.state.tab,url:f.state.tab.url};
  assert.equal((await f.gate.choose({...msg,visit:'stale'},sender,{})).ok,false);
  assert.equal(f.state.calls.length,0);
  assert.equal((await f.gate.choose(msg,sender,{})).ok,true);
  assert.equal((await f.gate.choose(msg,sender,{})).ok,false);
  assert.deepEqual(f.state.calls.map(r=>r.action),['choices.status','choices.choose']);
  await f.gate.forget(1);assert.equal(f.gate.cleaned.has(1),false);
});

test('an opening question for a parent website does not appear on a separately budgeted subdomain',async()=>{
  const f=fixture();f.policy.site_boundaries=['studio.example.com'];
  f.state.tab.url='https://studio.example.com/';await f.sync();
  assert.equal(f.state.calls.length,0);
  f.state.tab.url='https://m.example.com/';await f.sync();
  assert.equal(f.state.calls.length,1);
});
