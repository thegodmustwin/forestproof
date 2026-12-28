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
const log = {bytes, pairs:0, mobile:[], scenarios:[], external:[], errors:[]};
fs.mkdirSync(folder, {recursive:true});
const one = (page,id) => page.locator("#"+id);
const words = (page,id) => one(page,id).textContent();
const capture = (page,name) => page.screenshot({path:path.join(folder,name+".png"),fullPage:true});
const width = async page => assert.ok(await page.evaluate(
  () => document.documentElement.scrollWidth<=window.innerWidth
), "Horizontal overflow at "+page.viewportSize().width);
const layer = (page, view) => page.locator('[data-view="' + view + '"]');
const zone = (page, id) => page.locator('[data-zone="' + id + '"]');
const title = (page) => words(page, "answer");

async function reading(page, heading, detail, dates) {
  assert.equal(await title(page), heading);
  assert.equal(await words(page, "sentence"), detail);
  assert.ok((await words(page, "scope")).includes(dates));
  for (const id of ["announce", "summary"]) {
    const text = await words(page, id);
    assert.ok(text.includes(dates) && text.includes(heading) && text.includes(detail), id + " disagrees with the map");
    assert.ok(text.includes(await words(page, "hint")), id + " is missing the map key");
  }
  assert.equal(await page.locator("#pairs [aria-pressed=true]").count(), 1);
  assert.equal(await page.locator("[data-view][aria-pressed=true]").count(), 1);
}

// Derive the reference independently from the approved projection, never from the buttons.
async function checkPairs(page) {
  const model = JSON.parse(await words(page, "study"));
  const {width, height} = model.frame;
  const total = width * height;
  const masks = model.records.map(row => {
    const bits = Array.from(Buffer.from(row.mask, "base64"), n => n.toString(2).padStart(8, "0")).join("");
    return bits.slice(-total);
  });
  const areas = Array.from({length:10}, () => []);
  for (let i = 0; i < total; i++) {
    const y = Math.floor(i / width);
    const x = i % width;
    const col = x < 56 ? 0 : x < 111 ? 1 : 2;
    const row = y < 55 ? 0 : y < 111 ? 1 : 2;
    areas[row * 3 + col + 1].push(i);
    areas[0].push(i);
  }
  const days = ["13", "18", "20"];
  for (let block = 0; block < areas.length; block++) {
    const area = areas[block];
    const expected = [[0, 2], [1, 2], [0, 1]].map(([a, b]) => {
      const count = area.filter(i => masks[a][i] === "1" && masks[b][i] === "1").length;
      const label = days[a] + "–" + days[b] + " Dec";
      const share = count && count / area.length < .001 ? "<0.1%" : (100 * count / area.length).toFixed(1) + "%";
      const value = count.toLocaleString("en-US");
      return {label, value, share, heading:count ? share + " shared coverage" : "No shared view",
        detail:value + " of " + area.length.toLocaleString("en-US") + " points were usable on both dates.",
        dates:days[a] + " and " + days[b] + " Dec 2026"};
    });
    await one(page, "place").selectOption(String(block));
    // Snapshot the DOM for each pair in one browser round trip per block.
    const actual = await page.evaluate(labels => labels.map(label => {
      const choice = Array.from(document.querySelectorAll("#pairs button:not([hidden])"))
        .find(button => button.querySelector(".pair-date").textContent === label);
      choice.click();
      const get = id => document.getElementById(id).textContent;
      return {
        value: choice.querySelector("strong").textContent, share: choice.querySelector(".share").textContent,
        heading: get("answer"), detail: get("sentence"), scope: get("scope"),
        announcement: get("announce"), summary: get("summary"), stamp: get("stamp"),
        selected: document.querySelectorAll("#pairs [aria-pressed=true]").length
      };
    }), expected.map(item => item.label));
    for (const [index, ref] of expected.entries()) {
      const result = actual[index], description = model.zones[block] + " " + ref.label;
      for (const field of ["heading", "detail", "value", "share"]) {
        assert.equal(result[field], ref[field], description + " " + field);
      }
      assert.ok(result.stamp.includes(ref.label) && result.scope.includes(ref.dates), description);
      assert.equal(result.selected, 1);
      for (const text of [result.announcement, result.summary]) {
        assert.ok([model.zones[block], ref.dates, ref.heading, ref.detail].every(item => text.includes(item)), description);
      }
      log.pairs++;
    }
  }
}

async function checkPairPersistence(page) {
  const pairs = [
    {key:"02", label:"13–20 Dec"},
    {key:"12", label:"18–20 Dec"},
    {key:"01", label:"13–18 Dec"}
  ];
  let transitions = 0;
  for (let origin=0; origin<10; origin++) {
    for (const selected of pairs) {
      const result = await page.evaluate(({origin,selected,destinations}) => {
        const place=document.getElementById("place");
        const change=zone=>{
          place.value=String(zone);
          place.dispatchEvent(new Event("change",{bubbles:true}));
        };
        change(origin);
        const button=[...document.querySelectorAll("#pairs button:not([hidden])")]
          .find(item=>item.querySelector(".pair-date")?.textContent===selected.label);
        if(!button) return {error:"Could not select "+selected.label+" in block "+origin};
        button.click();
        const snapshots=[];
        for(const destination of destinations){
          if(destination===origin) continue;
          change(destination);
          const active=[...document.querySelectorAll("#pairs button[aria-pressed=true]")]
            .filter(item=>!item.hidden)
            .map(item=>item.querySelector(".pair-date")?.textContent);
          snapshots.push({
            destination,
            pair:new URLSearchParams(location.hash.slice(1)).get("pair"),
            active
          });
        }
        return {pair:new URLSearchParams(location.hash.slice(1)).get("pair"),snapshots};
      }, {origin,selected,destinations:Array.from({length:10},(_,index)=>index)});
      assert.equal(result.error,undefined,result.error);
      assert.equal(result.pair,selected.key,"Explicit date selection must be stored in the fragment");
      assert.equal(result.snapshots.length,9);
      for(const snapshot of result.snapshots){
        assert.equal(snapshot.pair,selected.key,
          selected.label+" changed while moving to block "+snapshot.destination);
        assert.deepEqual(snapshot.active,[selected.label],
          "The displayed selected pair must match the saved date pair");
        transitions++;
      }
    }
  }
  assert.equal(transitions,270);
  console.log("Explicit date pairs stayed fixed across all 270 area transitions.");
}

async function run(){
  const browser = await pw.chromium.launch({executablePath, timeout:60000});
  try {
    let gate;
    async function tab(w=1380, options={}){
      const page=await browser.newPage({viewport:{width:w,height:900},...options});
      page.setDefaultTimeout(30000);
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
    assert.equal(await one(p,"copy").count(),0);
    assert.ok(await one(p,"history").isHidden());
    assert.equal(await words(p,"hint"),
      "Blue marks points usable twice. Stripes mark gaps. These colours cannot establish forest loss.");
    await reading(p,"28.6% shared coverage","7,932 of 27,722 points were usable on both dates.","13 and 20 Dec 2026");
    await capture(p,"Desktop");
    await one(p,"best").click();
    await capture(p,"13-20");
    await one(p,"prev").click();
    await reading(p,"4.0% shared coverage","1,100 of 27,722 points were usable on both dates.","18 and 20 Dec 2026");
    assert.match(await words(p,"context"),/20 Dec alone, 7,932 points \(28\.6%\)/);
    await capture(p,"18-20");
    const prevURL=p.url();
    await layer(p,"first").click();
    await reading(p,"10.6% usable on 18 Dec","2,932 of 27,722 points were usable on 18 Dec.","18 Dec 2026");
    assert.ok(await one(p,"photo1").isVisible());
    assert.ok(await one(p,"photo2").isHidden());
    assert.match(await words(p,"hint"),/classification grid/);
    await layer(p,"end").click();
    await reading(p,"28.6% usable on 20 Dec","7,932 of 27,722 points were usable on 20 Dec.","20 Dec 2026");
    assert.ok(await one(p,"photo2").isVisible());
    assert.ok(await one(p,"history").isHidden());
    await layer(p,"last").click();
    assert.match(await words(p,"history"),/20 Dec7,932.*18 Dec1,832.*13 Dec17,958/);
    assert.match(await words(p,"hint"),/20 Dec · solid blue.*18 Dec · horizontal lines.*13 Dec · dots/);
    assert.doesNotMatch(await words(p,"history"),/2,932/);
    assert.match(await words(p,"unknown"),/Seen at least once during this window/);
    assert.match(await words(p,"summary"),/through 20 Dec.*18 Dec · 1,832/);
    await layer(p,"joint").click();
    await zone(p,2).click();
    await reading(p,"No shared view","0 of 3,025 points were usable on both dates.","18 and 20 Dec 2026");
    assert.match(await words(p,"context"),/13 Dec alone, all 3,025/);
    assert.doesNotMatch(await title(p),/100/);
    assert.match(await words(p,"trade"),/None of the three pairs/);
    await capture(p,"North");
    await zone(p,7).click();
    assert.match(await words(p,"scope"),/Southwest/);
    assert.match(await words(p,"older"),/1,076/);
    assert.match(await words(p,"best"),/15 points/);
    assert.match(await words(p,"long"),/15 points/);
    assert.match(await words(p,"best"),/18–20 Dec.*Tied for 20 Dec/);
    assert.match(await words(p,"long"),/13–20 Dec.*Tied for 20 Dec/);
    assert.match(await words(p,"trade"),/tie at 15.*1,076.*two days earlier/);
    await layer(p,"last").click();
    assert.match(await words(p,"history"),/20 Dec15.*18 Dec1,061.*13 Dec2,004/);
    await one(p,"older").click();
    assert.match(await words(p,"scope"),/Through 18 Dec/);
    assert.match(await words(p,"history"),/18 Dec1,076.*13 Dec2,004/);
    assert.doesNotMatch(await words(p,"history"),/20 Dec/);
    assert.doesNotMatch(await words(p,"hint"),/20 Dec/);
    assert.match(await words(p,"cutoff"),/through 18 Dec/);
    await capture(p,"Last-seen");
    await layer(p,"joint").click();
    assert.match(await words(p,"stamp"),/13–18 Dec/);
    assert.match(await words(p,"trade"),/two days earlier.*leaves out 20 Dec/);
    await reading(p,"34.9% shared coverage","1,076 of 3,080 points were usable on both dates.","13 and 18 Dec 2026");
    await capture(p,"Southwest");
    const exact=p.url();
    assert.ok(exact.endsWith("#block=7&pair=01&pick=older&view=joint"));
    const summary=await words(p,"summary");
    await p.goBack();
    await p.waitForFunction(()=>document.getElementById("scope").textContent.includes("Through 18 Dec"));
    await p.goForward();
    await p.waitForFunction(()=>document.getElementById("scope").textContent.includes("13 and 18 Dec"));
    assert.equal(p.url(),exact);
    await p.reload();
    assert.equal(await words(p,"summary"),summary);
    await zone(p,8).click();
    await reading(p,"1.6% shared coverage","47 of 3,025 points were usable on both dates.","13 and 18 Dec 2026");
    await one(p,"best").click();
    await reading(p,"58.9% shared coverage","1,782 of 3,025 points were usable on both dates.","13 and 20 Dec 2026");
    assert.match(await words(p,"trade"),/13–20 Dec.*1,782.*47/);
    await capture(p,"South");
    await p.goto(prevURL);
    await p.waitForFunction(()=>document.getElementById("scope").textContent.includes("Whole area"));
    await p.locator("#question summary").click();
    for(const [day,answer] of [["13",/before/],["18",/7,932/],["20",/after/]]){
      await one(p,"target").fill("2026-12-"+day);
      await one(p,"target").blur();
      assert.match(await words(p,"check"),answer);
    }
    await p.goto(local+"#block=8&pair=12&pick=prev&view=joint&day=2026-12-19");
    await one(p,"explore").waitFor({state:"visible"});
    const dayCheck=await words(p,"check");
    assert.match(dayCheck,/No observation was acquired on 19 Dec 2026/);
    assert.match(dayCheck,/1,782 of 3,025 points were usable on at least one earlier pass \(13 Dec and 18 Dec\) and at least one later pass \(20 Dec\)/);
    assert.match(dayCheck,/selected 18–20 Dec pair has 0 shared points/);
    assert.match(dayCheck,/cannot establish whether the surface changed on 19 Dec/);
    for(const id of ["announce","summary"]) assert.ok((await words(p,id)).includes(dayCheck),id+" must repeat the exact day explanation");
    await one(p,"older").click();
    assert.equal(await one(p,"target").inputValue(),"");
    assert.equal(await one(p,"target").getAttribute("max"),"2026-12-18");
    await p.goto(exact.replace("pair=01","pair=12"));
    await one(p,"selection-error").waitFor();
    assert.ok(await one(p,"explore").isHidden());
    assert.match(await words(p,"selection-error"),/unavailable/);
    await p.goto(local);
    await checkPairs(p);
    assert.equal(log.pairs,30);
    console.log("Checked all 27 block pairs and three whole-area pairs.");
    await p.goto(local);
    await checkPairPersistence(p);
    await p.close();
    for(const w of [320,390,430]){
      const m=await tab(w);
      await m.goto(local);
      await width(m);
      await capture(m,"Phone-"+w);
      await one(m,"place").focus();
      await m.keyboard.press("Tab");
      assert.equal(await m.evaluate(()=>document.activeElement.id),"best");
      assert.ok(await one(m,"best").evaluate(el=>el.matches(":focus-visible")));
      await m.keyboard.press("Tab");
      assert.equal(await m.evaluate(()=>document.activeElement.id),"prev");
      await m.keyboard.press("Enter");
      await reading(m,"4.0% shared coverage","1,100 of 27,722 points were usable on both dates.","18 and 20 Dec 2026");
      await m.keyboard.press("Tab");
      await m.keyboard.press("Tab");
      await m.keyboard.press("Enter");
      assert.match(await words(m,"scope"),/Northwest/);
      await one(m,"place").selectOption("7");
      await one(m,"older").click();
      await width(m);
      await reading(m,"34.9% shared coverage","1,076 of 3,080 points were usable on both dates.","13 and 18 Dec 2026");
      assert.ok(await m.evaluate(()=>{
        const choices=document.querySelector("#pairs").getBoundingClientRect();
        const map=document.querySelector("#frame").getBoundingClientRect();
        return choices.bottom < map.top && map.top-choices.bottom < 190 && choices.bottom < innerHeight;
      }),"Pair choices must be next to the map and visible before scrolling");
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
      assert(await m.evaluate(()=>document.querySelector(".map-caption").getBoundingClientRect().bottom <=
        document.querySelector(".zone span").getBoundingClientRect().top),"Stamp covers first marker");
      if(w===390) await capture(m,"Double-text");
      log.mobile.push({w,minimumTarget:size,keyboard:true,forcedColors:true,doubleText:true});
      await m.close();
    }
    console.log("Mobile, keyboard and enlarged-text checks passed.");
    const off=await tab(320,{javaScriptEnabled:false});
    await off.goto(local);
    assert.match(await words(off,"fallback"),/7,932 of 27,722 \(28\.6%\) shared/);
    assert.match(await words(off,"fallback"),/1,100 of 27,722 \(4\.0%\) shared/);
    assert.match(await words(off,"fallback"),/2,932 of 27,722 \(10\.6%\) shared/);
    assert.match(await words(off,"fallback"),/last usable date for 1,832 points was 18 Dec/);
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
        if (scenario==="missing" || scenario==="broken") {
          await layer(q,"first").click();
          assert.match(await words(q,"hint"),/Image unavailable/);
          assert.equal(await q.locator("#frame img:visible").count(),0);
        }
        if (scenario==="zero") {
          assert.equal(await title(q),"No shared view");
          await layer(q,"last").click();
          assert.equal(await title(q),"No usable view");
          assert.match(await words(q,"context"),/27,722 points had no usable date/);
        }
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
      console.log("Verified synthetic state",scenario);
    }
    assert.deepEqual(log.errors,[]);
    assert.deepEqual(log.external,[]);
    fs.writeFileSync(path.join(folder,"Browser.json"),JSON.stringify(log,null,2));
    console.log(JSON.stringify(log));
  } finally { await browser.close(); }
}
run().catch(e=>{console.error(log,String(e).slice(0,320),e.stack.split("\n").slice(-3));process.exitCode=1;});
