import {chromium} from 'playwright-core';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import fs from 'node:fs/promises';

const repo=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../..');
const base='http://127.0.0.1:18464';
const output=process.env.FORESTPROOF_SCREENSHOT_DIR||path.join(repo,'.tmp/public-archive-smoke');
await fs.mkdir(output,{recursive:true});
const server=spawn(process.env.PYTHON||'python',[
  '-u','-m','tools.sentinel_visibility.preview_fixture','--port','18464','--synthetic-catalog',
],{cwd:repo,stdio:['ignore','pipe','pipe']});
server.stderr.on('data',b=>process.stderr.write(b));
server.stdout.on('data',b=>process.stdout.write(b));
let browser;
async function fit(page){assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Horizontal overflow');}
try{
  for(let n=0;n<60;n++){
    try{const response=await fetch(base+'/discovery');if(response.ok)break;}
    catch{}
    if(n===59)throw new Error('Synthetic archive fixture did not start');
    await new Promise(resolve=>setTimeout(resolve,500));
  }
  browser=await chromium.launch({
    executablePath:process.env.FORESTPROOF_CHROME_EXECUTABLE||undefined,
    headless:true,timeout:60000,
    args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'],
  });

  for(const [name,width,height] of [['desktop',1440,1000],['mobile',390,844]]){
    const context=await browser.newContext({
      viewport:{width,height},hasTouch:width<600,isMobile:width<600,reducedMotion:'reduce',
    });
    const page=await context.newPage(),errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    try{
      assert.equal((await page.goto(base+'/discovery',{waitUntil:'networkidle'})).status(),200);
      const row=page.locator('.memory-result[data-grid="T37MBV"]').first();
      await row.waitFor({state:'visible'});
      const link=new URL(await row.locator('h3 a').getAttribute('href'),base);
      const observation=link.searchParams.get('memory');
      const version=link.searchParams.get('version');
      assert.ok(observation,'Discovery link must carry the stable observation ID');
      assert.match(version,/^[0-9a-f]{64}$/,'Discovery link must carry a full content version digest');

      assert.equal((await page.goto(link.href,{waitUntil:'networkidle'})).status(),200);
      const selected=page.locator('.memory-selected');
      await selected.waitFor({state:'visible'});
      await selected.scrollIntoViewIfNeeded();
      await fit(page);
      assert.equal(await selected.getAttribute('data-memory-record'),observation);
      assert.equal(await selected.getAttribute('data-memory-version'),version);
      assert.match(await selected.innerText(),/The map and rolling evidence panel still show the current rolling report/);
      assert.match(await page.locator('[data-atlas-grid-choice="T36MZE"]').getAttribute('aria-pressed'),/true/);
      assert.equal(await page.locator('[data-atlas-grid-choice="T37MBV"]').getAttribute('aria-pressed'),'false');

      const xray=selected.locator('.evidence-xray');
      await xray.locator('summary').click();
      assert.equal(await xray.locator('[data-xray-id]').innerText(),observation);
      assert.match(await xray.innerText(),/Source asset evidence/);
      assert.match(await xray.innerText(),/terms SHA-256/);
      const toLab=new URL(await xray.locator('[data-xray-route-link]').getAttribute('href'),base);
      assert.equal(toLab.searchParams.get('memory'),observation);
      assert.equal(toLab.searchParams.get('version'),version);
      await page.screenshot({path:path.join(output,`${name}-exact-archive-synthetic.png`),fullPage:true});

      await xray.locator('[data-xray-route-link]').click();
      await page.waitForURL('**/visibility?*');
      await fit(page);
      const labRecord=page.locator('.memory-selected');
      await labRecord.waitFor({state:'visible'});
      assert.equal(await labRecord.getAttribute('data-memory-record'),observation);
      assert.equal(await labRecord.getAttribute('data-memory-version'),version);
      const labXray=labRecord.locator('.evidence-xray');
      await labXray.locator('summary').click();
      assert.equal(await labXray.locator('[data-xray-id]').innerText(),observation);
      const toAtlas=new URL(await labXray.locator('[data-xray-route-link]').getAttribute('href'),base);
      assert.equal(toAtlas.searchParams.get('memory'),observation);
      assert.equal(toAtlas.searchParams.get('version'),version);
      await labXray.locator('[data-xray-route-link]').click();
      await page.waitForURL('**/atlas/geta?*');
      assert.equal(new URL(page.url()).searchParams.get('memory'),observation);
      assert.equal(new URL(page.url()).searchParams.get('version'),version);
      await fit(page);
      assert.deepEqual(errors,[]);
      console.log(JSON.stringify({viewport:name,syntheticFixture:true,exactVersion:'passed',atlasLabRoundTrip:'passed',rollingViewUnchanged:true}));
    }catch(error){
      await page.screenshot({path:path.join(output,`${name}-exact-archive-failure.png`),fullPage:true}).catch(()=>{});
      throw error;
    }finally{await context.close();}
  }
  console.log('Exact-version archive browser smoke passed at desktop and mobile widths using synthetic fixture data only.');
}finally{
  await browser?.close();
  server.kill('SIGTERM');
}
