import {chromium} from 'playwright-core';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import fs from 'node:fs/promises';

const repo=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../..');
const external=process.env.FORESTPROOF_PUBLIC_ORIGIN;
const base=external||'http://127.0.0.1:18463';
const output=process.env.FORESTPROOF_SCREENSHOT_DIR||path.join(repo,'.tmp/public-atlas-smoke');
await fs.mkdir(output,{recursive:true});
const server=external?null:spawn(process.env.PYTHON||'python',['-u','-m','tools.sentinel_visibility.preview_fixture','--port','18463'],{cwd:repo,stdio:['ignore','pipe','pipe']});
server?.stderr.on('data',b=>process.stderr.write(b));
let browser;
async function fit(page){assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Horizontal overflow');}
async function ready(page){await page.waitForFunction(()=>document.querySelector('[data-atlas-map]')?.dataset.ready==='true',{},{timeout:40000});}
try{
 for(let n=0;n<60;n++){try{const r=await fetch(base+'/atlas/geta');if(r.ok)break;}catch{}if(n===59)throw new Error('Public fixture did not start');await new Promise(r=>setTimeout(r,500));}
 browser=await chromium.launch({executablePath:process.env.FORESTPROOF_CHROME_EXECUTABLE||undefined,headless:true,timeout:60000,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 for(const [name,width] of [['desktop',1440],['mobile',390],['narrow',320]]){
  const context=await browser.newContext({viewport:{width,height:1000},hasTouch:width<600,isMobile:width<600,reducedMotion:'reduce'}),page=await context.newPage(),errors=[],outside=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('console',m=>{if(m.type()==='warning'||m.type()==='error')console.log(name,m.text())});
  page.on('request',r=>{if(new URL(r.url()).origin!==base)outside.push(r.url())});
  try{
   assert.equal((await page.goto(base+'/welcome',{waitUntil:'networkidle'})).status(),200);
   await fit(page);await page.screenshot({path:path.join(output,name+'-welcome.png'),fullPage:true});
   const transfer=await page.evaluate(()=>performance.getEntriesByType('resource').reduce((n,e)=>n+e.encodedBodySize,0));
   assert.ok(transfer<1_500_000,'Landing resource budget exceeded: '+transfer);
   await page.locator('.hero-actions a[href="/atlas/geta"]').click();await page.waitForURL('**/atlas/geta');
   await ready(page);await fit(page);
   assert.equal((await page.locator('[data-atlas-visible]').textContent()).trim(),'6,424');
   assert.equal((await page.locator('[data-atlas-vegetation]').textContent()).trim(),'6,346');
   assert.equal(await page.locator('[data-atlas-time-choice]').count(),3,'Timeline must show only the three dated report passes');
   assert.equal(await page.locator('[data-atlas-time-choice][data-time-date="2026-11-08"]').getAttribute('aria-current'),'date');
   assert.match(await page.locator('[data-atlas-time-live]').innerText(),/8 Nov 2026.*T36MZE.*23\.2%/);
   await page.locator('[data-atlas-time-choice][data-time-date="2026-11-13"]').click();
   assert.equal((await page.locator('[data-atlas-visible]').textContent()).trim(),'3');
   assert.equal(await page.locator('[data-atlas-date]').inputValue(),'2026-11-13');
   assert.equal(await page.locator('[data-atlas-time-choice][data-time-date="2026-11-13"]').getAttribute('aria-current'),'date');
   assert.match(await page.locator('[data-atlas-time-live]').innerText(),/13 Nov 2026.*T36MZE.*<0\.1%/);
   if(width<600)assert.equal(await page.locator('.atlas-time-hint').isVisible(),true,'Mobile timeline must explain horizontal browsing');
   await page.locator('[data-atlas-time-choice][data-time-date="2026-11-08"]').focus();await page.keyboard.press('Enter');
   assert.equal((await page.locator('[data-atlas-visible]').textContent()).trim(),'6,424','Keyboard selection must update the evidence panel');
   assert.match(page.url(),/date=2026-11-08/,'The chosen date should remain shareable in the URL');
   if(width<600){
    assert.equal(await page.locator('.atlas-mobile-sheet').getAttribute('open'),null,'Mobile evidence sheet should start closed');
    assert.equal(await page.locator('[data-atlas-date-compact]').isVisible(),true,'Compact date must remain visible');
    assert.equal(await page.locator('[data-atlas-date-compact]').isEnabled(),true,'Compact date must remain usable');
    assert.equal(await page.locator('[data-atlas-date-compact]').inputValue(),'2026-11-08');
   }
   await page.screenshot({path:path.join(output,name+'-atlas-2d.png'),fullPage:true});
   await page.locator('[data-map-terrain]').click();assert.equal(await page.locator('[data-map-terrain]').getAttribute('aria-pressed'),'true');
   await page.waitForTimeout(800);await ready(page);await page.screenshot({path:path.join(output,name+'-atlas-3d.png'),fullPage:true});
   await page.locator('[data-map-terrain]').click();assert.equal(await page.locator('[data-map-terrain]').getAttribute('aria-pressed'),'false');
   const input=width<600?'[data-atlas-date-compact]':'[data-atlas-date]';
   await page.locator(input).selectOption('2026-11-13');assert.equal((await page.locator('[data-atlas-visible]').textContent()).trim(),'3');
   if(width<600)await page.locator('.atlas-mobile-sheet > summary').click();
   await page.locator('[data-atlas-grid-choice="T37MBV"]').click();assert.match((await page.locator('[data-atlas-image-state]').textContent()).trim(),/No published image/);
   await page.reload({waitUntil:'networkidle'});await ready(page);assert.equal(await page.locator('[data-atlas-grid-choice="T37MBV"]').getAttribute('aria-pressed'),'true');
   const atlasTransfer=await page.evaluate(()=>performance.getEntriesByType('resource').reduce((n,e)=>n+e.encodedBodySize,0));assert.ok(atlasTransfer<5_000_000,'Atlas resource budget exceeded: '+atlasTransfer);
   if(width<600)await page.locator('.atlas-mobile-sheet > summary').click();
   await page.locator('[data-atlas-laboratory]').first().click();await page.waitForURL('**/visibility?*');
   await page.waitForLoadState('networkidle');assert.equal(await page.locator('[data-visible-count]').innerText(),'3');await fit(page);
   assert.deepEqual(errors,[]);assert.deepEqual(outside,[]);
   console.log(JSON.stringify({name,landingBytes:transfer,atlasBytes:atlasTransfer,geography:'ready',terrain:'toggled',selection:'passed'}));
  }catch(error){await page.screenshot({path:path.join(output,name+'-failure.png'),fullPage:true}).catch(()=>{});console.error(await page.locator('[data-map-message]').textContent().catch(()=>''));throw error;}finally{await context.close();}
 }
 const nojs=await browser.newContext({javaScriptEnabled:false,viewport:{width:390,height:844}}),np=await nojs.newPage();
 await np.goto(base+'/welcome');assert.equal(await np.locator('a[href="/atlas/geta"]').count()>0,true);
 await np.goto(base+'/atlas/geta');assert.equal(await np.locator('[data-atlas-archive]').getAttribute('open'),'');
 await np.locator('[data-atlas-time-choice][data-time-date="2026-11-10"]').click();
 assert.match(np.url(),/date=2026-11-10#pass-2026-11-10/,'No-script timeline link should land on the exact archived observation');
 assert.equal(await np.locator('#pass-2026-11-10').isVisible(),true);await fit(np);await nojs.close();
 const blocked=await browser.newContext({viewport:{width:390,height:844}}),bp=await blocked.newPage();
 await bp.addInitScript(()=>{const original=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(type,...args){return type.includes('webgl')?null:original.call(this,type,...args)};});
 await bp.goto(base+'/atlas/geta',{waitUntil:'networkidle'});await bp.waitForFunction(()=>document.querySelector('[data-map-message]').textContent.includes('unavailable'));
 assert.equal((await bp.locator('[data-atlas-visible]').textContent()).trim(),'6,424');
 assert.equal(await bp.locator('.atlas-mobile-sheet').getAttribute('open'),null);
 assert.equal(await bp.locator('[data-atlas-date-compact]').isVisible(),true);
 assert.equal(await bp.locator('[data-atlas-date-compact]').isEnabled(),true);
 await bp.locator('[data-atlas-date-compact]').selectOption('2026-11-13');
 assert.equal((await bp.locator('[data-atlas-visible]').textContent()).trim(),'3');
 await bp.locator('[data-atlas-date-compact]').selectOption('2026-11-08');
 const reference=bp.locator('.atlas-reference');
 assert.equal(await bp.locator('.atlas-reference image[href="/assets/geta-relief.png"]').count(),1);
 const box=()=>reference.getAttribute('viewBox').then(v=>v.split(/\s+/).map(Number));
 const originalBox=await box();await bp.locator('[data-map-zoom="in"]').click();assert.ok((await box())[2]<originalBox[2]);
 await bp.locator('[data-map-reset]').click();assert.deepEqual(await box(),originalBox);
 await reference.focus();await bp.keyboard.press('ArrowRight');assert.ok((await box())[0]>originalBox[0]);
 await bp.locator('[data-map-reset]').click();
 assert.equal(await bp.locator('[data-atlas-map]').isVisible(),false,'Failed canvas must not intercept relief-map pointers');
 assert.equal(await bp.locator('[data-atlas-fallback]').isVisible(),false,'Use one readable geographic caption');
 await reference.evaluate(el=>{const r=el.getBoundingClientRect();window.scrollTo(0,window.scrollY+r.top+r.height/2-window.innerHeight/2);});
 const bounds=await reference.boundingBox();
 await bp.mouse.move(bounds.x+bounds.width/2,bounds.y+bounds.height/2);await bp.mouse.down();
 await bp.mouse.move(bounds.x+bounds.width/2+35,bounds.y+bounds.height/2,{steps:4});await bp.mouse.up();
 assert.ok((await box())[0]<originalBox[0],'Pointer drag must pan the relief map');await bp.locator('[data-map-reset]').click();
 await fit(bp);await bp.screenshot({path:path.join(output,'mobile-no-webgl.png'),fullPage:true});await blocked.close();
 const discovery=await browser.newContext({viewport:{width:390,height:844}}),dp=await discovery.newPage();
 await dp.goto(base+'/discovery',{waitUntil:'networkidle'});await dp.locator('[data-discovery-form]:visible').waitFor();
 assert.equal(await dp.locator('[data-kind="observation"]').count(),6);
 await dp.locator('#query').fill('8 November 2026');assert.equal(await dp.locator('[data-kind="observation"]:visible').count(),2);
 await dp.locator('#query').fill('T36MZE');assert.equal(await dp.locator('[data-kind="observation"]:visible').count(),3);
 await dp.locator('#query').fill('forest loss');assert.equal(await dp.locator('[data-search-record]:visible').count(),0);assert.match(await dp.locator('[data-empty]').innerText(),/No qualified/);
 await dp.locator('#query').fill('13 November 2026');await dp.reload({waitUntil:'networkidle'});
 assert.equal(await dp.locator('#query').inputValue(),'13 November 2026');
 assert.match(await dp.locator('[data-kind="observation"][data-grid="T36MZE"][data-date="2026-11-13"] h3 a').getAttribute('href'),/grid=T36MZE&date=2026-11-13/);
 await fit(dp);await dp.screenshot({path:path.join(output,'mobile-discovery.png'),fullPage:true});await discovery.close();
 const comparison=await browser.newContext({viewport:{width:390,height:844}}),cp=await comparison.newPage();
 await cp.goto(base+'/visibility',{waitUntil:'networkidle'});await cp.locator('#compare-observations').scrollIntoViewIfNeeded();
 await cp.waitForFunction(()=>[...document.querySelectorAll('[data-time-image]')].length===2&&[...document.querySelectorAll('[data-time-image]')].every(i=>i.complete&&i.naturalWidth>0));
 assert.match(await cp.locator('[data-time-coverage="2026-11-08"]').textContent(),/6,424/);
 assert.match(await cp.locator('[data-time-coverage="2026-11-13"]').textContent(),/3 of 27,722/);
 await cp.locator('[data-time-reveal]').focus();await cp.keyboard.press('End');assert.equal(await cp.locator('[data-time-reveal]').inputValue(),'100');
 await cp.locator('[data-time-zoom]').fill('200');assert.equal(await cp.locator('[data-time-canvas]').evaluate(e=>e.style.width),'200%');
 await fit(cp);await cp.screenshot({path:path.join(output,'mobile-time-machine.png'),fullPage:true});await comparison.close();
 console.log('Public geographic smoke passed; no-script and WebGL-failure reading retained.');
}finally{await browser?.close();if(server)server.kill('SIGTERM');}
