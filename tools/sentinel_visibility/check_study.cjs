// Local preview and synthetic states only. External traffic is rejected.
const pw = require("playwright-core");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const {pathToFileURL} = require("node:url");
const [preview, fixtures, folder, executablePath] = process.argv.slice(2);
const local = pathToFileURL(preview).href;
const bytes = fs.statSync(preview).size;
const js = fs.readFileSync(path.join(__dirname,"assets","geta-study.js"));
const log = {bytes, mobile:[], scenarios:[], external:[], errors:[]};
fs.mkdirSync(folder, {recursive:true});
const one = (page,id) => page.locator("#"+id);
const words = (page,id) => one(page,id).textContent();
const capture = (page,name) => page.screenshot({path:path.join(folder,name+".png"),fullPage:true});
const width = async page => assert.ok(await page.evaluate(
  () => document.documentElement.scrollWidth<=window.innerWidth
), "Horizontal overflow at "+page.viewportSize().width);
async function run(){
  const browser = await pw.chromium.launch({executablePath});
  try {
    let gate;
    async function tab(w=1380, options={}){
      const page=await browser.newPage({viewport:{width:w,height:900},...options});
      page.setDefaultTimeout(20000);
      page.on("pageerror",err=>log.errors.push(err.message));
      await page.route("**/*",async route=>{
        const url=route.request().url();
        if(url===local || url.startsWith(local+"#")) return route.continue();
        if(url.startsWith("https://example.invalid/")){
          const filename=new URL(url).pathname.split("/").pop();
          if(filename==="geta-study.js"){
            await gate;
            return route.fulfill({contentType:"text/javascript",body:js});
          }
          if(["cloudy","zero","failed","missing","correction","unavailable","broken"].includes(filename)){
            const file=filename==="broken"?"cloudy":filename;
            let body=fs.readFileSync(path.join(fixtures,file+".html"),"utf8");
            if(filename==="broken") body=body.replace(/base64,[A-Za-z0-9+/=]+/g,"base64,ZmFpbA==");
            return route.fulfill({status:file==="unavailable"?410:200,contentType:"text/html; charset=utf-8",body});
          }
        }
        log.external.push(url.split("?")[0]); return route.abort();
      });
      return page;
    }
    assert(bytes<1024*1024);
    const p=await tab();
    await p.goto(local);
    await width(p);
    assert.match(await words(p,"best"),/7,932/);
    assert.match(await words(p,"prev"),/1,100/);
    assert.match(await words(p,"older"),/2,932/);
    assert.match(await words(p,"history"),/17,958/);
    assert.equal(await one(p,"copy").count(),0);
    await capture(p,"Desktop");
    await one(p,"best").click();
    await capture(p,"13-20");
    await one(p,"prev").click();
    await capture(p,"18-20");
    const prevURL=p.url();
    await p.locator('[data-zone="7"]').click();
    assert.match(await words(p,"scope"),/Southwest/);
    assert.match(await words(p,"older"),/1,076/);
    assert.match(await words(p,"best"),/15 points/);
    assert.match(await words(p,"long"),/15 points/);
    await one(p,"older").click();
    assert.match(await words(p,"scope"),/18 Dec/);
    assert.doesNotMatch(await words(p,"history"),/20 Dec/);
    assert.match(await words(p,"stamp"),/13–18 Dec/);
    await capture(p,"Southwest");
    const exact=p.url();
    const summary=await one(p,"summary").textContent();
    assert.match(summary,/1,076/);
    await p.goBack();
    await p.waitForFunction(()=>document.getElementById("scope").textContent.includes("20 Dec"));
    await p.goForward();
    await p.waitForFunction(()=>document.getElementById("scope").textContent.includes("18 Dec"));
    assert.equal(p.url(),exact);
    await p.reload();
    assert.equal(await one(p,"summary").textContent(),summary);
    await p.locator('[data-view="last"]').click();
    await capture(p,"Last-seen");
    await p.goto(prevURL);
    await p.waitForFunction(()=>document.getElementById("scope").textContent.includes("Whole area"));
    await p.locator("#question summary").click();
    for(const [day,answer] of [["13",/before/],["18",/7,932/],["20",/after/]]){
      await one(p,"target").fill("2026-12-"+day);
      await one(p,"target").blur();
      assert.match(await words(p,"check"),answer);
    }
    await p.goto(exact.replace("pair=01","pair=12"));
    await one(p,"fallback").waitFor();
    assert.match(await words(p,"fallback"),/unavailable/);
    await p.close();
    for(const w of [320,390,430]){
      const m=await tab(w);
      await m.goto(local);
      await width(m);
      await capture(m,"Phone-"+w);
      await one(m,"place").focus();
      await m.keyboard.press("Tab");
      await m.keyboard.press("Enter");
      assert.match(await words(m,"scope"),/Northwest/);
      await one(m,"place").selectOption("7");
      await one(m,"older").click();
      await width(m);
      assert.match(await words(m,"hint"),/1,076/);
      const size=await m.locator("button:visible,select:visible").evaluateAll(nodes=>
        Math.min(...nodes.map(e=>Math.min(e.getBoundingClientRect().height,e.getBoundingClientRect().width))));
      assert(size>=44);
      if(w===390) await capture(m,"Phone-southwest");
      await m.emulateMedia({forcedColors:"active",reducedMotion:"reduce"});
      await width(m);
      if(w===390) await capture(m,"High-contrast");
      await m.emulateMedia({forcedColors:"none"});
      await m.addStyleTag({content:"html{font-size:200% !important}"});
      await width(m);
      assert(await m.evaluate(()=>document.querySelector(".tag").getBoundingClientRect().bottom <=
        document.querySelector(".zone span").getBoundingClientRect().top),"Stamp covers first marker");
      if(w===390) await capture(m,"Double-text");
      log.mobile.push({w,minimumTarget:size,keyboard:true,forcedColors:true,doubleText:true});
      await m.close();
    }
    const off=await tab(320,{javaScriptEnabled:false});
    await off.goto(local);
    assert.match(await words(off,"fallback"),/7,932/);
    assert.match(await off.locator("body").innerText(),/Copernicus/);
    await width(off);
    await capture(off,"No-script");
    await off.close();
    const q=await tab(1100);
    await q.addInitScript(()=>Object.defineProperty(navigator,"clipboard",{
      value:{writeText:async text=>{window.copiedStudy=text;}}
    }));
    for(const [scenario,msg] of Object.entries({cloudy:/Cloudy scene/,failed:/check failed/,correction:/Corrected revision/,missing:/Image unavailable/,broken:/Image unavailable/,zero:/No usable view/,unavailable:/Study unavailable/})){
      let release;
      gate = new Promise(resolve=>{release=resolve;});
      await q.goto("https://example.invalid/"+scenario,{waitUntil:"commit"});
      if(scenario!=="unavailable"){
        await one(q,"fallback").waitFor({state:"visible"});
        assert(await one(q,"explore").isHidden());
        release();
        await one(q,"explore").waitFor();
        if(scenario==="correction"){
          await q.locator("summary").nth(1).click();
          await one(q,"copy").click();
          const copy=await q.evaluate(()=>window.copiedStudy);
          assert.match(copy,/\?v=[a-f0-9]{64}#block=0&pair=12/);
          assert(copy.includes(await one(q,"summary").textContent()));
        }
      }else await q.locator("h1").waitFor();
      assert.match(await q.locator("body").innerText(),msg);
      await capture(q,"Test-"+scenario);
      log.scenarios.push(scenario);
    }
    assert.deepEqual(log.errors,[]);
    assert.deepEqual(log.external,[]);
    fs.writeFileSync(path.join(folder,"Browser.json"),JSON.stringify(log,null,2));
    console.log(JSON.stringify(log));
  } finally { await browser.close(); }
}
run().catch(e=>{console.error(log,String(e).slice(0,320),e.stack.split("\n").slice(-3));process.exitCode=1;});
