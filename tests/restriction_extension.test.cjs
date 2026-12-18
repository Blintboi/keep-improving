const {test}=require('node:test');
const assert=require('node:assert/strict');
const {siteDecision,focusRules,redirectTarget,choicePolicy,choiceCoverKeys}=require('../gametime/browser_extension/policy.js');
const base={active:false,mode:'blocklist',block:[],allow:[]};
const entry={key:'a',name:'Fixture',domains:['example.com'],all:false,kind:'cover',minutes:3,grant:null};
test('focus answer only lifts the matching host and tab, never an independent cover',()=>{
  const host='example.com';
  const p={...base,active:true,block:[host,'other.test'],without_focus:base,
    choice_rules:[{domains:[host],focus:true}],choiceGrants:[{host,keys:['@focus'],tabId:74}]};
  assert.deepEqual(choiceCoverKeys(host,p),['@focus']);
  assert.equal(siteDecision(host,p).kind,'cover');
  assert.equal(siteDecision(host,choicePolicy(p,['@focus'],host)).kind,'');
  assert.equal(siteDecision('other.test',choicePolicy(p,['@focus'],'other.test')).kind,'cover');
  assert.deepEqual(focusRules(p).filter(r=>r.action.type==='allow' && r.condition.tabIds).map(r=>r.condition.tabIds),[[74]]);
  p.restrictions=[entry];
  assert.equal(siteDecision(host,choicePolicy(p,['@focus'],host)).kind,'cover');
  assert.equal(focusRules(p).some(r=>r.action.type==='allow' && r.condition.tabIds),false);
  p.restrictions=[];p.choice_rules[0].focus=false;
  assert.equal(siteDecision(host,choicePolicy(p,['@focus'],host)).kind,'cover');
});
test('custom restriction works independently of focus and covers subdomains',()=>{
  const p={...base,restrictions:[entry]};
  assert.equal(siteDecision('video.example.com',p).kind,'cover');
  assert.equal(siteDecision('example.com.attacker.com',p).kind,'');
  assert.equal(focusRules(p).length,1);
});
test('save allowance is limited to its tab token and expires',()=>{
  const p={...base,restrictions:[{...entry,minutes:0,grant:{subject:'site:example.com:abc',until:200}}]};
  assert.equal(siteDecision('example.com',p,'abc',100).kind,'');
  assert.equal(siteDecision('example.com',p,'other',100).kind,'cover');
  assert.equal(siteDecision('example.com',p,'abc',200).kind,'cover');
});
test('another restriction or focus block cannot be bypassed by a grant',()=>{
  const p={...base,restrictions:[{...entry,grant:{subject:'site:example.com:abc',until:Date.now()/1000+100}},
    {...entry,key:'b',minutes:0}],tabGrants:[{tabId:7,host:'example.com',token:'abc'}]};
  assert.equal(siteDecision('example.com',p,'abc').minutes,0);
  assert.ok(focusRules(p).every(r=>r.action.type!=='allow'));
  p.restrictions.pop(); p.active=true; p.block=['example.com'];
  assert.equal(siteDecision('example.com',p,'abc').kind,'cover');
});
test('allow rules are restricted to one tab and matching domain',()=>{
  const p={...base,restrictions:[{...entry,grant:{subject:'site:example.com:abc',until:Date.now()/1000+100}}],
    tabGrants:[{tabId:7,host:'example.com',token:'abc'}]};
  const allow=focusRules(p).find(r=>r.action.type==='allow');
  assert.deepEqual(allow.condition.tabIds,[7]); assert.deepEqual(allow.condition.requestDomains,['example.com']);
});
test('explicit close wins over covering',()=>{
  assert.equal(siteDecision('example.com',{...base,restrictions:[entry,{...entry,kind:'close'}]}).kind,'close');
});

test('active break exposes its deadline without permitting save allowance',()=>{
  const p={...base,restrictions:[{...entry,minutes:0,break_until:200}]};
  const result=siteDecision('example.com',p,'',100);
  assert.equal(result.kind,'cover'); assert.equal(result.minutes,0); assert.equal(result.break_until,200);
  assert.equal(siteDecision('example.com',p,'',200).break_until,undefined);
});
test('break redirects only to its explicit website and cannot override another block',()=>{
  const redirect={...entry,kind:'redirect',minutes:0,redirect_url:'https://example.com/rest?q=1'};
  const grant={tabId:7,host:'example.com',token:'abc',url:redirect.redirect_url};
  const p={...base,restrictions:[redirect],redirectGrants:[grant]};
  assert.equal(siteDecision('example.com',p).kind,'redirect');
  assert.equal(redirectTarget(grant,p),'https://example.com/rest?q=1');
  const allow=focusRules(p).find(r=>r.action.type==='allow');
  assert.deepEqual(allow.condition.tabIds,[7]);
  assert.match('https://example.com/rest?q=1',new RegExp(allow.condition.regexFilter));
  assert.doesNotMatch('https://example.com/rest?q=2',new RegExp(allow.condition.regexFilter));
  const blocked={...p,restrictions:[redirect,{...entry,key:'other'}]};
  assert.equal(redirectTarget(grant,blocked),'');
  assert.ok(focusRules(blocked).every(r=>r.action.type!=='allow'));
  const dotted={...redirect,redirect_url:'https://example.com./rest'};
  const dottedGrant={...grant,url:dotted.redirect_url};
  assert.equal(redirectTarget(dottedGrant,{...base,restrictions:[dotted,{...entry,key:'other'}]}),'');
});
test('an empty destination means the browser new tab without an HTTP allow rule',()=>{
  const redirect={...entry,kind:'redirect',minutes:0,redirect_url:''};
  const grant={tabId:7,host:'example.com',token:'abc',url:''};
  const policy={...base,restrictions:[redirect],redirectGrants:[grant]};
  assert.equal(siteDecision('example.com',policy).kind,'redirect');
  assert.equal(redirectTarget(grant,policy),'about:newtab');
  assert.ok(focusRules(policy).every(rule=>rule.action.type!=='allow'));
});
test('a regular restriction takes priority over a simultaneous break and allows saving',()=>{
  const regular={...entry,key:'regular',minutes:3,is_break:false,
    grant:{subject:'site:example.com:abc',until:Date.now()/1000+100}};
  const pause={...entry,key:'pause',kind:'close',minutes:0,is_break:true,break_until:Date.now()/1000+60};
  const policy={...base,restrictions:[pause,regular],tabGrants:[{tabId:7,host:'example.com',token:'abc'}]};
  assert.equal(siteDecision('example.com',policy,'other').kind,'cover');
  assert.equal(siteDecision('example.com',policy,'other').minutes,3);
  assert.equal(siteDecision('example.com',policy,'other').break_until,undefined);
  assert.equal(siteDecision('example.com',policy,'abc').kind,'');
  assert.deepEqual(focusRules(policy).find(rule=>rule.action.type==='allow').condition.tabIds,[7]);
  policy.restrictions=[pause];
  assert.equal(siteDecision('example.com',policy,'abc').kind,'close');
});
test('a carried grant outranks a break only in the granted tab',()=>{
  const grant={subject:'site:example.com:abc',until:Date.now()/1000+100};
  const primary={...entry,key:'regular',grant,minutes:0,is_break:false,grant_only:true};
  const pause={...entry,key:'pause',kind:'close',minutes:0,is_break:true,break_until:Date.now()/1000+200};
  const policy={...base,restrictions:[primary,pause],tabGrants:[{tabId:7,host:'example.com',token:'abc'}]};
  assert.equal(siteDecision('example.com',policy,'abc').kind,'');
  assert.equal(siteDecision('example.com',policy,'other').kind,'close');
  const rules=focusRules(policy);
  assert.equal(rules.filter(rule=>rule.action.type==='redirect').length,1);
  assert.deepEqual(rules.find(rule=>rule.action.type==='allow').condition.tabIds,[7]);
});

test('parent restrictions and choice covers omit separately configured descendants in navigation and open tabs',()=>{
  const {choiceCoverKeys}=require('../gametime/browser_extension/policy.js');
  const root='youtube.com',child='studio.youtube.com',leaf='live.studio.youtube.com';
  const p={...base,site_boundaries:[child,leaf],restrictions:[{...entry,domains:[root],choice_cover:true}]};
  assert.equal(siteDecision('m.youtube.com',p).kind,'cover');
  for(const host of [child,'beta.'+child,leaf,'notyoutube.com']){
    assert.equal(siteDecision(host,p).kind,'');assert.deepEqual(choiceCoverKeys(host,p),[]);
  }
  assert.deepEqual(focusRules(p)[0].condition.excludedRequestDomains,[child,leaf]);
  p.restrictions[0].domains.push(child);
  assert.equal(siteDecision('beta.'+child,p).kind,'cover');
  assert.equal(siteDecision(leaf,p).kind,'');
  assert.deepEqual(focusRules(p)[1].condition.excludedRequestDomains,[leaf]);
  Object.assign(p,{active:true,block:[root],wide_block:[root]});
  assert.equal(siteDecision(leaf,p).kind,'cover');
  assert.deepEqual(focusRules(p)[0].condition.requestDomains,[root]);
  assert.equal(focusRules(p)[0].condition.excludedRequestDomains,undefined);
});
