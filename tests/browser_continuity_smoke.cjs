// Real Brave, a restartable desktop, and disposable profiles. No user's data.
const fs=require('node:fs/promises'),path=require('node:path'),os=require('node:os');
const {spawn}=require('node:child_process'),{setTimeout:delay}=require('node:timers/promises');
const assert=require('node:assert/strict');
async function until(fn,label,timeout=30000) {const end=Date.now()+timeout;while(Date.now()<end){const result=await fn().catch(()=>null);if(result)return result;await delay(150);}throw Error('Timed out: '+label);}
(async()=>{
  const [browserPath,pythonPath]=process.argv.slice(2),report=path.resolve(process.argv[4] || 'test-reports/browser-continuity-2400/browser');
  const liveExpiry=process.argv.includes('--live-expiry');
  const navigation=process.argv.includes('--navigation');
  const usageChoice=navigation || liveExpiry || process.argv.includes('--usage-choice');
  await fs.mkdir(report,{recursive:true});
  // A new run uses a new subfolder so failed evidence is retained.
  const run=await fs.mkdtemp(path.join(report,'run-')),root=await fs.mkdtemp(path.join(os.tmpdir(),'gtm-continuity-'));
  let fixture,browser,connection,worker,page;
  const startFixture=()=>{fixture=spawn(pythonPath,['tests/browser_continuity_fixture.py',run],{windowsHide:true,stdio:['ignore','pipe','pipe']});
    fixture.stdout.on('data',b=>fs.appendFile(path.join(run,'desktop.log'),b));fixture.stderr.on('data',b=>fs.appendFile(path.join(run,'desktop.log'),b));};
  const stopFixture=async()=>{await fs.writeFile(path.join(run,'stop-fixture'),'stop');await until(()=>Promise.resolve(fixture.exitCode!==null),'desktop stopped',15000);await fs.rm(path.join(run,'stop-fixture'));};
  const status=async()=>JSON.parse(await fs.readFile(path.join(run,'status.json'),'utf8'));
  try {
    if(usageChoice)await fs.writeFile(path.join(run,'usage-choice-test'),'enabled');
    if(navigation)await fs.writeFile(path.join(run,'navigation-test'),'enabled');
    if(liveExpiry)await fs.writeFile(path.join(run,'live-expiry'),'enabled');
    startFixture();const pairing=await until(async()=>JSON.parse(await fs.readFile(path.join(run,'fixture.json'),'utf8')),'desktop fixture');
    const profile=path.join(root,'profile');
    browser=spawn(browserPath,[`--user-data-dir=${profile}`,'--headless=new','--remote-debugging-port=0','--enable-unsafe-extension-debugging','--no-first-run','--no-default-browser-check','--disable-background-networking','about:blank'],{windowsHide:true,stdio:'ignore'});
    const lines=await until(async()=>String(await fs.readFile(path.join(profile,'DevToolsActivePort'))).trim().split('\n'),'browser');
    connection=await cdp(`ws://127.0.0.1:${lines[0]}${lines[1]}`);
    const targets=()=>fetch(`http://127.0.0.1:${lines[0]}/json/list`).then(r=>r.json());
    const targetPage=async id=>cdp((await until(async()=>(await targets()).find(t=>t.id===id),'target')).webSocketDebuggerUrl);
    const settings=await connection.call('Target.createTarget',{url:'chrome://extensions/'}),settingsPage=await targetPage(settings.targetId);
    await until(()=>settingsPage.evaluate("typeof chrome.developerPrivate?.updateProfileConfiguration==='function'"),'developer settings');
    await settingsPage.evaluate('new Promise(r=>chrome.developerPrivate.updateProfileConfiguration({inDeveloperMode:true},r))');
    settingsPage.close();await connection.call('Target.closeTarget',{targetId:settings.targetId});
    const loaded=await connection.call('Extensions.loadUnpacked',{path:path.resolve('gametime/browser_extension')});
    const getWorker=async()=>cdp((await until(async()=>(await targets()).find(t=>t.type==='service_worker'&&t.url.startsWith(`chrome-extension://${loaded.id}/`)),'worker')).webSocketDebuggerUrl);
    worker=await getWorker();await until(()=>worker.evaluate("typeof continuity!=='undefined'"),'worker ready');
    await worker.evaluate(`chrome.storage.local.set({pairing:${JSON.stringify({port:pairing.port,token:pairing.token})},browser:'brave'})`);
    await until(async()=>{await worker.evaluate('sync()');return worker.evaluate('!!continuity.model?.value.snapshot?.path');},'initial snapshot');
    const web=await connection.call('Target.createTarget',{url:'about:blank'});page=await targetPage(web.targetId);
    page.on('Fetch.requestPaused',params=>{
      const serverRedirect=navigation && new URL(params.request.url).pathname==='/redirect';
      const markup='<!doctype html><title>Continuity fixture</title><h1>Browser activity fixture</h1><a id="direct" href="https://example.net/direct">Second site</a><a id="new" href="https://example.net/new" target="_blank">New tab</a><a id="redirect" href="https://example.com/redirect">Redirect to second site</a>';
      return page.call('Fetch.fulfillRequest',{requestId:params.requestId,responseCode:serverRedirect?302:200,responseHeaders:serverRedirect?[{name:'Location',value:'https://example.net/landing'}]:[{name:'Content-Type',value:'text/html'}],body:Buffer.from(serverRedirect?'':markup).toString('base64')}).catch(()=>{});
    });
    await page.call('Fetch.enable',{patterns:[{urlPattern:'https://example.com/*',requestStage:'Request'},{urlPattern:'https://example.net/*',requestStage:'Request'}]});
    await page.call('Page.navigate',{url:'https://example.com/continuity'});await page.call('Page.bringToFront');
    if(navigation) {
      const covered=async (client,name)=>{
        await until(async()=>{await worker.evaluate('sync()');return client.evaluate(`location.protocol==='chrome-extension:' && document.querySelector('#reason')?.textContent===${JSON.stringify(name)} && !!document.querySelector('#opening-choices button:not(:disabled)')`);},name+' cover',12000);
      };
      const work=async client=>client.evaluate("document.querySelector('#opening-choices button:not(:disabled)').click()");
      await covered(page,'Offline website budget');await work(page);
      await until(()=>page.evaluate("location.hostname==='example.com' && !!document.querySelector('#direct')"),'first site opens');
      await page.evaluate("document.querySelector('#direct').click()");
      await covered(page,'Second website budget');
      const history=await page.call('Page.getNavigationHistory');
      console.log('Blocked link reaches second rule. History:',history.currentIndex,history.entries.map(e=>e.url));
      await page.call('Page.navigateToHistoryEntry',{entryId:history.entries[history.currentIndex-1].id});
      await until(async()=>{await worker.evaluate('sync()');return page.evaluate("location.hostname==='example.com' && !!document.querySelector('#new')");},'one Back step returns to previously admitted first site');
      console.log('Back reaches first site');
      const old=new Set((await targets()).map(t=>t.id));
      await page.evaluate("document.querySelector('#new').click()",true);
      const newTab=await until(async()=>(await targets()).find(t=>t.type==='page' && !old.has(t.id)),'new tab target');
      const newPage=await cdp(newTab.webSocketDebuggerUrl);
      try { await newPage.call('Page.bringToFront');await covered(newPage,'Second website budget'); }
      finally {newPage.close();await connection.call('Target.closeTarget',{targetId:newTab.id});}
      await page.call('Page.bringToFront');
      await until(async()=>await page.evaluate("!!document.querySelector('#redirect') && !document.querySelector('#keep-improving-opening-choice')"),'original page still usable');
      await page.evaluate("document.querySelector('#redirect').click()");
      await covered(page,'Second website budget');
      await work(page);
      await until(()=>page.evaluate("location.hostname==='example.net' && location.pathname==='/landing' && !!document.querySelector('h1')"),'restores actual redirect destination');
      const result={passed:true,direct:true,back:true,newTab:true,serverRedirect:true,restoredDestination:true};
      await fs.writeFile(path.join(run,'result.json'),JSON.stringify(result));console.log(JSON.stringify(result));return;
    }
    if(usageChoice) {
      const activeState=()=>worker.evaluate('({tab:websiteChoices.pending?.tabId,options:websiteChoices.pending?.value.options,visit:websiteChoices.visit?.token})');
      const readChoice=()=>page.evaluate("location.protocol==='chrome-extension:' && document.getElementById('heading')?.textContent==='Why are you opening this?' && [...document.querySelectorAll('#opening-choices button')].map(b=>[b.firstChild.textContent,b.disabled,b.querySelector('small')?.textContent])");
      const clickInline=async label=>{
        const {root}=await page.call('DOM.getDocument',{depth:-1,pierce:true});
        function visit(n){if(n.nodeName==='BUTTON' && n.children?.[0]?.nodeValue===label)return n;return [...n.children||[],...n.shadowRoots||[]].map(visit).find(Boolean);}
        const node=visit(root);assert.ok(node, label);
        const {object}=await page.call('DOM.resolveNode',{nodeId:node.nodeId});
        await page.call('Runtime.callFunctionOn',{objectId:object.objectId,functionDeclaration:'function(){this.click();}'});
      };
      if(liveExpiry) {
        await until(async()=>{await worker.evaluate('sync()');return (await activeState()).tab;},'normal purpose overlay');
        await page.evaluate("window.originalDocument='kept'");
        await clickInline('Just checking');
        await until(async()=>!await page.evaluate("!!document.querySelector('#keep-improving-opening-choice')"),'metered answer accepted');
        await fs.writeFile(path.join(run,'scenario.json'),JSON.stringify({expiry:true}));
        await until(async()=>{await worker.evaluate('sync()');return (await activeState()).options?.some(o=>o.locked_until<0);},'same-document expiry asks for a fresh purpose');
      } else {
        await until(async()=>{await worker.evaluate('sync()');return readChoice();},'expired cover asks before loading website');
      }
      const visit=(await activeState()).visit;
      // The final metered sample can straddle the threshold. Establish the
      // baseline after the cover has suspended further measurement.
      await delay(2150);await worker.evaluate('sync()');
      const usedAtCover=(await status()).web_used;
      assert.ok(liveExpiry ? usedAtCover>=600 && usedAtCover<603 : usedAtCover===600);
      for(let i=0;i<3;i++) {
        await delay(2150);await worker.evaluate('sync()');
        assert.equal((await activeState()).visit,visit);
        if(liveExpiry) {
          const state=await activeState();assert.ok(state.options.some(o=>o.id==='checking' && o.locked_until<0));
          assert.equal(await page.evaluate('window.originalDocument'),'kept');
        } else {
          assert.deepEqual(await readChoice(),[['For work',false,'Unlimited openings'],['Just checking',true,'2 of 2 visits left today · Daily time used up']]);
          await page.evaluate("document.querySelectorAll('#opening-choices button')[1].click()");
          assert.equal(await page.evaluate("document.querySelector('#extra').hidden"),true);
        }
      }
      const unanswered=await status();assert.equal(unanswered.web_used,usedAtCover);
      assert.deepEqual(unanswered.answers,liveExpiry?[['checking',1]]:[]);
      if(liveExpiry)await clickInline('For work');
      else await page.evaluate("document.querySelector('#opening-choices button').click()");
      await until(async()=>{await worker.evaluate('sync()');return page.evaluate("location.hostname==='example.com' && !document.querySelector('#keep-improving-opening-choice')");},'work opens website');
      for(let i=0;i<3;i++) {
        await delay(2150);await worker.evaluate('sync()');
        assert.equal(await page.evaluate('location.hostname'),'example.com');
        assert.equal((await activeState()).visit,visit);
        if(liveExpiry)assert.equal(await page.evaluate('window.originalDocument'),'kept');
      }
      await page.call('Page.navigate',{url:'https://example.com/another-path'});
      await until(async()=>await page.evaluate("location.pathname==='/another-path' && !document.querySelector('#keep-improving-opening-choice')"),'same host navigation stays admitted');
      const after=await status();assert.equal(after.web_used,usedAtCover);assert.deepEqual(after.answers,liveExpiry?[['checking',1],['work',1]]:[['work',1]]);
      await fs.writeFile(path.join(run,'scenario.json'),JSON.stringify({hard_focus:true}));
      await until(async()=>{await worker.evaluate('sync()');return page.evaluate("location.protocol==='chrome-extension:' && !document.querySelector('#opening-choices button')");},'unrelated Focus is still enforced');
      const result={passed:true,checkedAt600:true,stableAcrossRefresh:true,liveExpiry,sameHostNavigation:true,countedOptionLocked:true,hardFocusStillBlocks:true,profile:run};
      await fs.writeFile(path.join(run,'result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));return;
    }
    await delay(1200);await worker.evaluate('sync()');
    const online=await status();
    await fs.writeFile(path.join(run,'scenario.json'),JSON.stringify({remaining:7,budget:online.wellbeing+6}));
    await until(async()=>(await status()).focus.running,'started focus');await fs.rm(path.join(run,'scenario.json'));
    await worker.evaluate('sync()');await until(()=>worker.evaluate('continuity.model.value.snapshot.focus.running'),'timer snapshot');
    const before=await status(),started=Date.now();await stopFixture();
    for(let i=0;i<5;i++){await delay(2000);await worker.evaluate('sync()');}
    const offline=await worker.evaluate('({connected:continuity.connected,value:continuity.model.value,policy})');
    assert.equal(offline.connected,false);assert.equal(offline.value.snapshot.focus.total,1);assert.equal(offline.value.snapshot.focus.running,false);
    assert.ok(offline.value.records.length>0);assert.equal(await page.evaluate('location.protocol'),'chrome-extension:','offline budget covers the real tab');
    const stream=offline.value.stream;
    await worker.evaluate('setTimeout(()=>chrome.runtime.reload(),50)');worker.close();await delay(500);worker=await getWorker();
    await until(()=>worker.evaluate('!!continuity.model?.value.snapshot'),'worker restored');
    assert.equal(await worker.evaluate('continuity.model.value.stream'),stream);
    assert.equal(await worker.evaluate('continuity.model.value.snapshot.focus.total'),1);
    const panel=await connection.call('Target.createTarget',{url:`chrome-extension://${loaded.id}/panel.html#focus`});page.close();page=await targetPage(panel.targetId);
    await page.call('Emulation.setDeviceMetricsOverride',{width:1280,height:850,deviceScaleFactor:1,mobile:false});
    await until(()=>page.evaluate("document.querySelector('#heading')?.textContent==='Browser mode' && !!document.querySelector('#offline-clock')"),'offline panel');
    await fs.writeFile(path.join(run,'offline-en.png'),Buffer.from((await page.call('Page.captureScreenshot',{format:'png'})).data,'base64'));
    const click=async name=>page.evaluate(`(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent===${JSON.stringify(name)});if(!b)return false;b.click();return true;})()`);
    assert.ok(await click('Start focus'));await until(()=>worker.evaluate('continuity.model.value.snapshot.focus.running'),'offline start');
    await delay(1800);assert.ok(await click('Pause'));await until(()=>worker.evaluate('!continuity.model.value.snapshot.focus.running'),'offline pause');
    await worker.evaluate("continuity.model.value.snapshot.language='hu';continuity.save()");
    await page.call('Emulation.setDeviceMetricsOverride',{width:1000,height:700,deviceScaleFactor:1,mobile:false});
    await page.call('Page.reload');await until(()=>page.evaluate("document.querySelector('#heading')?.textContent==='Böngészős mód'"),'Hungarian offline panel');
    await fs.writeFile(path.join(run,'offline-hu.png'),Buffer.from((await page.call('Page.captureScreenshot',{format:'png'})).data,'base64'));
    const pending=await worker.evaluate('JSON.parse(JSON.stringify(continuity.model.value.records))');
    await fs.writeFile(path.join(run,'pending.json'),JSON.stringify(pending,null,2));
    startFixture();await until(async()=>{await worker.evaluate('sync()');return worker.evaluate('continuity.connected && continuity.model.value.records.length===0');},'reconnected and acknowledged');
    const after=await until(async()=>{const value=await status();return value.focus.rounds===1 && !value.focus.running && value;},'imported desktop counters');
    const gained=(after.totals.site || 0)-(before.totals.site || 0),elapsed=(Date.now()-started)/1000;
    assert.ok(gained>2 && gained<elapsed+2,`offline website time ${gained} / ${elapsed}`);
    const replay=await fetch(`http://127.0.0.1:${pairing.port}/continuity`,{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+pairing.token},
      body:JSON.stringify({version:1,stream,browser:'brave',records:pending.slice(0,128)})}).then(r=>r.json());
    assert.equal(replay.ok,true);await delay(600);const final=await status();
    assert.equal(final.focus.rounds,1);assert.equal(final.totals.site,after.totals.site,'replay cannot add website time');
    const result={passed:true,worker_restart_preserved_journal:true,offline_budget_enforced:true,offline_focus_completed_once:true,offline_controls_preserved:true,
      replay_preserved_totals:true,offline_website_seconds:gained,elapsed_seconds:elapsed,profile:run};
    await fs.writeFile(path.join(run,'result.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
  } catch(error) {
    if(worker) console.log(await worker.evaluate('({busy,connected:continuity.connected,snapshot:!!continuity.model?.value.snapshot,error:continuity.error,records:continuity.model?.value.records.length,restrictions:policy.restrictions})').catch(()=>null));
    if(page) {console.log(await page.evaluate('document.body.innerText').catch(()=>null));const shot=await page.call('Page.captureScreenshot',{format:'png'}).catch(()=>null);if(shot)await fs.writeFile(path.join(run,'failure.png'),Buffer.from(shot.data,'base64'));}
    console.log('Evidence: '+run);throw error;
  } finally {
    if(fixture && fixture.exitCode===null) await stopFixture().catch(()=>fixture.kill());
    page?.close();worker?.close();if(connection){await connection.call('Browser.close').catch(()=>{});connection.close();}
    if(browser && browser.exitCode===null){await delay(500);browser.kill();}
    if(path.resolve(root).startsWith(path.join(os.tmpdir(),'gtm-continuity-'))) await fs.rm(root,{recursive:true,force:true,maxRetries:5,retryDelay:500});
  }
})().catch(error=>{console.error(error);process.exitCode=1;});

async function cdp(url) {
  const socket=new WebSocket(url),requests=new Map(),listeners=new Map();let id=0;
  await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
  socket.onmessage=event=>{const reply=JSON.parse(event.data);if(reply.method){listeners.get(reply.method)?.(reply.params);return;}const item=requests.get(reply.id);if(!item)return;requests.delete(reply.id);clearTimeout(item.timer);reply.error?item.reject(Error(JSON.stringify(reply.error))):item.resolve(reply.result);};
  socket.onclose=()=>{for(const item of requests.values()){clearTimeout(item.timer);item.reject(Error('Target closed'));}requests.clear();};
  return {close:()=>socket.close(),on:(name,fn)=>listeners.set(name,fn),call(method,params={}){return new Promise((resolve,reject)=>{const request=++id,timer=setTimeout(()=>{requests.delete(request);reject(Error('CDP timeout: '+method));},15000);requests.set(request,{resolve,reject,timer});socket.send(JSON.stringify({id:request,method,params}));});},
    async evaluate(expression,userGesture=false){const value=await this.call('Runtime.evaluate',{expression,userGesture,awaitPromise:true,returnByValue:true});if(value.exceptionDetails)throw Error(JSON.stringify(value.exceptionDetails));return value.result.value;}};
}
