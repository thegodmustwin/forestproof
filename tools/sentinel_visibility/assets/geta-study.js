(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const model = JSON.parse($("study").textContent);
  const {records, frame, zones, version} = model;
  const {width, height} = frame;
  const n = width * height;
  const masks = records.map(record => {
    const bytes = atob(record.mask), offset = bytes.length * 8 - n;
    return Uint8Array.from({length:n}, (_, i) =>
      (bytes.charCodeAt((i + offset) >> 3) >> (7 - (i + offset) % 8)) & 1);
  });
  const dates = records.map(r => Number(r.date.slice(-2)));
  const day = i => dates[i] + " Dec";
  const format = x => x.toLocaleString("en-US");
  const pct = (a,b) => b ? (a > 0 && a / b < .001 ? "<0.1" : (100*a/b).toFixed(1)) + "%" : "No sample";
  const title = i => zones[i] + (i ? " · block " + i : "");
  const choices = ["best", "prev", "older", "long"];
  const views = ["first", "end", "joint", "last"];
  const pixels = document.querySelector("canvas");
  const ctx = pixels.getContext("2d");
  const colors = ["#427eae", "#86c8ff", "#d2edff"];
  const boxes = Array.from({length:10}, () => []);
  for (let i=0; i<n; i++) {
    const x = i % width, y = Math.floor(i / width);
    boxes[0].push(i);
    boxes[1 + Number(x>=56) + Number(x>=111) + 3*(Number(y>=55) + Number(y>=111))].push(i);
  }
  let zone=0, mode="best", view="first", target="";
  const sum = test => boxes[zone].reduce((total,i) => total + Number(test(i)), 0);
  function compare(a,b) {
    const count = sum(i => masks[a][i] && masks[b][i]);
    return {a,b,count, gap:dates[b]-dates[a], label:dates[a] + "–" + day(b)};
  }
  function last(i, anchor) {
    for (let j=anchor; j>=0 && dates[anchor]-dates[j]<=7; j--) if (masks[j][i]) return j;
    return -1;
  }
  function draw(pair) {
    const joint = view === "joint", history = view === "last";
    const source = view === "end" ? pair.b : pair.a;
    const photo = $("photo"+source);
    const missing = !photo || (photo.complete && !photo.naturalWidth);
    records.forEach((r,i) => {
      if ($("photo"+i)) $("photo"+i).hidden = history || missing || i!==source;
    });
    $("stamp").textContent = (history ? "Last seen · " + day(pair.b) : joint ? pair.label : day(source)) + " 2026";
    $("hint").textContent = history
      ? "Lighter blues mark more recent views. Stripes mark unseen points. Use the dated counts for this selection."
      : joint ? "Blue marks points usable on both dates. Stripes mark gaps. The earlier image sits underneath."
      : "True colour on " + day(source) + ". Pick a numbered block or choose the whole area.";
    if (joint && !missing) $("hint").textContent = format(pair.count) + " points usable on both dates. Blue shows overlap and stripes show gaps over the " + day(pair.a) + " image.";
    if (!history && missing) $("hint").textContent = "Image unavailable for " + day(source) +
      ". Counts still come from its classification." + (joint ? " Blue marks overlap. Stripes mark gaps." : "");
    ctx.clearRect(0,0,pixels.width,pixels.height);
    pixels.hidden = !(joint || history || missing);
    if (pixels.hidden) return;
    if (!joint && !history) {
      ctx.fillStyle="#213637"; ctx.fillRect(0,0,pixels.width,pixels.height);
      return;
    }
    for (let i=0; i<n; i++) {
      const x=i%width, y=Math.floor(i/width);
      const k = history ? last(i,pair.b) : (masks[pair.a][i] && masks[pair.b][i] ? 2 : -1);
      ctx.fillStyle = k<0 ? ((x+y)%5 === 0 ? "#8397a9" : "#182734e3")
                          : (history ? colors[k] : "#39aaffbf");
      ctx.fillRect(x*2, y*2, 2, 2);
    }
  }

  function checkTarget(pair) {
    if (!target) return "Choose a day between 13 and " + day(pair.b) + " to test coverage on either side.";
    const when = Number(target.slice(-2));
    const passes = dates.map((d,i)=>i).filter(i=>i<=pair.b);
    const before = passes.filter(i=>dates[i]<when);
    const after = passes.filter(i=>dates[i]>when);
    const any = (group,i) => group.some(j=>masks[j][i]);
    const both = sum(i => any(before,i) && any(after,i));
    const on = dates.indexOf(when);
    const exact = on<0 ? "No pass included that day." : format(sum(i=>masks[on][i])) + " points usable that day.";
    const gaps = [];
    if (!sum(i=>any(before,i))) gaps.push("before");
    if (!sum(i=>any(after,i))) gaps.push("after");
    return when + " Dec 2026 · " + exact + " " + (gaps.length
      ? "No usable view " + gaps.join(" or ") + " this day."
      : format(both) + " points usable both before and after this day.") +
      " These dates cannot tell us whether or when a change happened.";
  }

  function fragment(pair) {
    return "#block=" + zone + "&pair=" + pair.a + pair.b + "&pick=" + mode +
      "&view=" + view + (target ? "&day=" + target : "");
  }
  function render(push=false, expected="") {
    const total = boxes[zone].length;
    const prev = compare(1,2), oldest = compare(0,2), older = compare(0,1);
    const best = oldest.count > prev.count ? oldest : prev;
    if (mode==="prev" && best===prev || mode==="long" && best===oldest) mode="best";
    const options = {best,prev,older,long:oldest}, pair=options[mode];
    $("target").max = records[pair.b].date;
    $("target").setCustomValidity("");
    if (target && target > $("target").max) target="";
    const hash=fragment(pair);
    if (expected && hash!==expected) {
      $("explore").hidden=true;
      $("fallback").hidden=false;
      $("fallback").textContent="This selection is unavailable. Open the original study link to choose a valid pair.";
      return;
    }
    $("explore").hidden=false;
    $("fallback").hidden=true;
    if (push && location.hash!==hash) {
      const prefix = location.protocol === "file:" ? "" : "?v=" + version;
      history.pushState(null,"",prefix + hash);
    }
    $("place").value=zone;
    $("target").value=target;
    document.querySelectorAll(".zone").forEach(b=>b.setAttribute("aria-pressed",Number(b.dataset.zone)===zone));
    $("zones").classList.toggle("selected",zone!==0);
    document.querySelectorAll("[data-view]").forEach(b=>{
      b.setAttribute("aria-pressed",b.dataset.view===view);
      if (["first","end"].includes(b.dataset.view)) b.textContent=day(b.dataset.view==="first"?pair.a:pair.b);
    });
    draw(pair);
    const counts=[0,0,0], historyText=[];
    let unseen=0;
    for(const i of boxes[zone]) {
      const k=last(i,pair.b);
      if(k<0) unseen++;
      else counts[k]++;
    }
    const latest=counts[2] ? 2 : counts[1] ? 1 : counts[0] ? 0 : -1;
    $("scope").textContent=title(zone) + "  /  As of " + day(pair.b) + " 2026";
    $("answer").textContent=latest<0 ? "No usable view" : day(latest) + " · " + pct(counts[latest],total) + " usable";
    $("sentence").textContent=latest<0 ? "None of the included dates has usable points here." :
      "Last visible on " + day(latest) + " at " + format(counts[latest]) + " of " + format(total) + " sample points. " +
      (counts[latest]===total ? "That covers this entire selection." : "The rest need a different date.");
    $("history").replaceChildren();
    for(let j=pair.b;j>=0;j--) {
      const row=document.createElement("div");
      row.style.setProperty("--swatch",colors[j]);
      row.innerHTML='<div class="track-label"><span>'+day(j)+'</span><span>'+format(counts[j])+
        ' · '+pct(counts[j],total)+'</span></div><div class="track"><div style="width:'+100*counts[j]/total+'%"></div></div>';
      $("history").append(row);
      historyText.push(day(j)+" · "+format(counts[j]));
    }
    $("unknown").textContent="Last usable date for each point. " + format(unseen) + " unseen in this window.";
    $("explain").textContent="Only compare the same points visible on both dates. Each share uses all " +
      format(total) + " points in this selection.";
    for (const id of choices) {
      const p=options[id], button=$(id);
      button.hidden = (id==="long" && best!==prev) || (id==="prev" && best===prev);
      const name=id==="best" ? (best.count ? (best===prev ? "Best · previous pass" : "Best for 20 Dec") : "No overlap · previous pass") :
        id==="prev" ? "Previous pass" : id==="long" ? "Seven-day pair" : "Earlier pair · ends 18 Dec";
      button.setAttribute("aria-pressed",mode===id);
      button.innerHTML='<span class="item"><small>'+name+'</small>'+p.gap+' days apart</span>'+
        '<span class="pair">'+p.label+'<strong>'+format(p.count)+' points · '+pct(p.count,total)+'</strong></span>';
    }
    $("trade").textContent = (mode==="older" ? "This pair ends two days earlier. " :
      best.count===0 ? "Neither earlier pass overlaps the 20 Dec view. " :
      oldest.count===prev.count ? "The previous pass ties for best. We favour the closer date. " :
      best===prev ?  "The previous pass has the most overlap. " :
      "For 20 Dec, using 13 Dec instead of 18 Dec adds " + format(best.count-prev.count) + " shared points. ") +
      (older.count>best.count && mode!=="older" ? "The older pair covers more, but ends on 18 Dec." :
       "These are the available dates within seven days.");
    $("check").textContent=checkTarget(pair);
    if(target) $("question").open=true;
    if (push && mode==="older" && !target) $("question").open=false;
    const summary="Geta research area, Kenya · "+title(zone)+" · "+pair.label+" 2026 ("+pair.gap+" days apart). "+
      format(pair.count)+" of "+format(total)+" points usable on both dates ("+pct(pair.count,total)+"). "+
      "Last usable by date — "+historyText.join(", ")+". Unseen · "+format(unseen)+". "+
      (target ? $("check").textContent+" " : "") +
      document.querySelector(".limit").textContent+" Contains modified Copernicus Sentinel data [2026].";
    $("announce").textContent=summary+" View · "+$("stamp").textContent+". "+$("hint").textContent;
    $("summary").textContent=summary+" Study "+version+". "+frame.area+" · "+model.method+".";
    if(model.share) {
      const url=location.origin+location.pathname+"?v="+version+hash;
      $("copied").textContent="";
      $("copy").onclick=async()=>{
        try {
          await navigator.clipboard.writeText($("summary").textContent+"\n"+url);
          $("copied").textContent="Summary and exact link copied.";
        } catch { $("copied").textContent=url; }
      };
    }
  }
  function restore() {
    const p=new URLSearchParams(location.hash.slice(1));
    zone=Number(p.get("block"));
    if (!Number.isInteger(zone) || zone<0 || zone>9) zone=0;
    mode=choices.includes(p.get("pick")) ? p.get("pick") : "best";
    view=views.includes(p.get("view")) ? p.get("view") : "first";
    target=/^2026-12-(1[3-9]|20)$/.test(p.get("day")) ? p.get("day") : "";
    render(false,location.hash);
  }
  function select(i) { zone=i; render(true); }
  $("place").onchange=e=>select(Number(e.target.value));
  document.querySelectorAll(".zone").forEach(b=>b.onclick=()=>select(Number(b.dataset.zone)));
  document.querySelectorAll("[data-view]").forEach(b=>b.onclick=()=>{view=b.dataset.view;render(true);});
  for (const id of choices) $(id).onclick=()=>{mode=id;view="joint";render(true);};
  $("target").onchange=e=>{
    if(!e.target.validity.valid) { e.target.reportValidity(); e.target.value=target; return; }
    target=e.target.value;
    render(true);
  };
  document.querySelectorAll("#frame img").forEach(el=>el.onerror=restore);
  window.addEventListener("hashchange",restore);
  restore();
})();
