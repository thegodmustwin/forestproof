/* ForestProof geographic atlas. Real geometry and dated public aggregates only. */
(() => {
  "use strict";
  const root = document.documentElement;
  const archive = document.querySelector("[data-atlas-archive]");
  const host = document.querySelector("[data-atlas-map]");
  if (!archive || !host) return;
  const observations = Array.from(archive.querySelectorAll("[data-observation-date]")).map(pass => ({
    date: pass.dataset.observationDate,
    label: pass.querySelector("time")?.textContent || pass.dataset.observationDate,
    tiles: Array.from(pass.querySelectorAll("[data-grid]")).map(row => ({
      grid: row.dataset.grid, observationId: row.dataset.observationId, identityBasis: row.dataset.identityBasis || "forestproof-derived-date-grid", visible: Number(row.dataset.visible), sampled: Number(row.dataset.sampled), vegetation: Number(row.dataset.vegetation),
    })),
  }));
  const valid = observations.length && observations.every(pass => /^\d{4}-\d{2}-\d{2}$/.test(pass.date) && pass.tiles.length && pass.tiles.every(tile =>
    /^T\d{2}[A-Z]{3}$/.test(tile.grid) && Number.isInteger(tile.visible) && Number.isInteger(tile.sampled) && Number.isInteger(tile.vegetation) && tile.sampled > 0 && tile.visible >= 0 && tile.visible <= tile.sampled && tile.vegetation >= 0 && tile.vegetation <= tile.visible));
  const text = (selector, value) => { const node = document.querySelector(selector); if (node) node.textContent = value; };
  function updateEvidenceXray(pass, tile) {
    const panel = document.querySelector("[data-xray-dynamic]");
    if (!panel) return;
    const set = (selector, value) => { const node = panel.querySelector(selector); if (node) node.textContent = value; };
    const dateNode = panel.querySelector("[data-xray-date]");
    if (dateNode) { dateNode.dateTime = pass.date; dateNode.textContent = pass.date; }
    set("[data-xray-id]", tile.observationId);
    set("[data-xray-grid]", tile.grid);
    set("[data-xray-visible]", count.format(tile.visible));
    set("[data-xray-sampled]", count.format(tile.sampled));
    set("[data-xray-vegetation]", count.format(tile.vegetation));
    set("[data-xray-unassessed]", count.format(tile.sampled - tile.visible));
    set("[data-xray-identity]", tile.identityBasis.includes("source-date-grid-item")
      ? "The stable key uses a validated source item plus its date and grid. It is a ForestProof continuity key, not a provider URL."
      : "The stable key is derived from this report's date and grid; it does not identify a retained provider item.");
    const image = Boolean(images[tile.grid + ":" + pass.date]);
    set("[data-xray-image]", image
      ? "A matching, published Sentinel-2 image crop is available."
      : "No published image crop matches this date and grid.");
    const imageLink = panel.querySelector("[data-xray-image-link]");
    if (imageLink) imageLink.hidden = !image;
    const routeLink = panel.querySelector("[data-xray-route-link]");
    if (routeLink) {
      const url = new URL("/visibility", location.origin);
      url.searchParams.set("observation", tile.observationId);
      url.searchParams.set("grid", tile.grid);
      url.searchParams.set("date", pass.date);
      routeLink.href = url.pathname + url.search;
      routeLink.hidden = false;
    }
    const related = panel.querySelector("[data-xray-related]");
    if (related) {
      related.replaceChildren();
      const matches = observations.filter(item => item.date !== pass.date && item.tiles.some(candidate => candidate.grid === tile.grid));
      if (!matches.length) {
        const item = document.createElement("li");
        item.dataset.xrayRelatedEmpty = "";
        item.textContent = "No other date in this grid is included in the current report.";
        related.append(item);
      }
      matches.forEach(item => {
        const relatedTile = item.tiles.find(candidate => candidate.grid === tile.grid);
        const link = document.createElement("a"), row = document.createElement("li");
        const url = new URL("/atlas/geta", location.origin);
        url.searchParams.set("observation", relatedTile.observationId);
        url.searchParams.set("grid", relatedTile.grid);
        url.searchParams.set("date", item.date);
        url.hash = "obs-" + relatedTile.observationId;
        link.href = url.pathname + url.search + url.hash;
        link.textContent = item.label + " · " + relatedTile.grid + " · exact observation";
        row.append(link); related.append(row);
      });
    }
  }
  const message = value => text("[data-map-message]", value);
  const count = new Intl.NumberFormat("en-KE");
  let map = null, geo = null, mapReady = false, imageVisible = true, terrainActive = false, terrainQualified = false;
  let fallbackReady=false, fallbackView=null, fallbackHome=null;
  let grid = valid ? observations[0].tiles[0].grid : "T36MZE", date = valid ? observations[0].date : null;
  let unavailableRequest = null;
  const dateInput = document.querySelector("[data-atlas-date]");
  const compactDate = document.querySelector("[data-atlas-date-compact]");
  const timeLinks = Array.from(document.querySelectorAll("[data-atlas-time-choice]"));
  const terrainButton = document.querySelector("[data-map-terrain]");
  const imageButton = document.querySelector("[data-map-image]");
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const narrowViewport=window.matchMedia("(max-width:760px)");
  const evidenceSheet=document.querySelector(".atlas-mobile-sheet");
  if(evidenceSheet && narrowViewport.matches)evidenceSheet.open=false;
  narrowViewport.addEventListener("change",event=>{if(evidenceSheet&&!event.matches)evidenceSheet.open=true;});
  const images = JSON.parse(document.getElementById("context-images")?.textContent || "{}");
  function share(tile) { const value = tile.visible / tile.sampled * 100; return !tile.visible ? "0%" : value < .1 ? "<0.1%" : value.toFixed(1) + "%"; }
  function selected() { const pass = observations.find(pass => pass.date === date); return {pass,tile:pass?.tiles.find(tile => tile.grid === grid)}; }
  function clearest() { return observations.reduce((best,pass) => { const next=pass.tiles.find(t=>t.grid===grid), prior=best.tiles.find(t=>t.grid===grid); return next && (!prior || next.visible/next.sampled>prior.visible/prior.sampled) ? pass : best; }, observations[0]); }
  function readLocation() {
    if (!valid) return;
    const params = new URL(location.href).searchParams;
    const one=(key)=>{const values=params.getAll(key);return values.length===1?values[0]:null;};
    const requestedId=one("observation"),requestedGrid=one("grid"),requestedDate=one("date");
    const hasId=params.has("observation"),hasGrid=params.has("grid"),hasDate=params.has("date");
    if([["observation",hasId,requestedId],["grid",hasGrid,requestedGrid],["date",hasDate,requestedDate]].some(([,present,value])=>present&&value===null)){
      unavailableRequest="malformed";return;
    }
    const tileRecords=observations.flatMap(pass=>pass.tiles.map(tile=>({pass,tile})));
    unavailableRequest=null;
    if(hasId){
      if(!requestedId){unavailableRequest="observation";return;}
      const match=tileRecords.find(item=>item.tile.observationId===requestedId);
      if(match&&(!hasGrid||requestedGrid===match.tile.grid)&&(!hasDate||requestedDate===match.pass.date)){grid=match.tile.grid;date=match.pass.date;return;}
      unavailableRequest="observation";return;
    }
    if(hasGrid||hasDate){
      const match=hasGrid&&hasDate?tileRecords.find(item=>item.tile.grid===requestedGrid&&item.pass.date===requestedDate):null;
      if(match){grid=match.tile.grid;date=match.pass.date;return;}
      unavailableRequest="date-or-grid";return;
    }
    grid = observations[0].tiles.some(t=>t.grid===grid) ? grid : observations[0].tiles[0].grid;
    date = clearest().date;
  }
  function writeLocation() { const url = new URL(location.href),tile=selected().tile;if(!tile)return;url.searchParams.set("grid",grid);url.searchParams.set("date",date);url.searchParams.set("observation",tile.observationId);history.replaceState(null,"",url.pathname+url.search+url.hash); }
  function update(announce = false) {
    if (!valid) return;
    const {pass,tile}=selected();
    if(unavailableRequest||!pass||!tile){
      const exact=document.querySelector("[data-atlas-selected-evidence]"),missing=document.querySelector("[data-atlas-unavailable]"),requestStatus=document.querySelector("[data-atlas-request-status]");
      document.querySelectorAll("[data-atlas-laboratory]").forEach(link=>{link.hidden=true;link.removeAttribute("href");});
      if(exact)exact.hidden=true;if(missing)missing.hidden=false;if(requestStatus)requestStatus.hidden=false;
      dateInput.selectedIndex=-1;compactDate.selectedIndex=-1;
      document.querySelectorAll("[data-atlas-time-choice]").forEach(link=>{link.removeAttribute("aria-current");});
      imageButton.disabled=true;host.dataset.selectedGrid="";host.dataset.selectedDate="";
      if(mapReady&&map.getLayer("observation-image"))map.removeLayer("observation-image");
      if(mapReady&&map.getSource("observation-image"))map.removeSource("observation-image");
      text("[data-atlas-time-live]","The exact linked observation is not in the currently published report. No other date has been selected.");
      return;
    }
    const exact=document.querySelector("[data-atlas-selected-evidence]"),missing=document.querySelector("[data-atlas-unavailable]"),requestStatus=document.querySelector("[data-atlas-request-status]");
    if(exact)exact.hidden=false;if(missing)missing.hidden=true;if(requestStatus)requestStatus.hidden=true;
    dateInput.value=date;
    compactDate.value=date;
    const value=share(tile);
    document.querySelectorAll("[data-atlas-grid-choice]").forEach(button=>button.setAttribute("aria-pressed",String(button.dataset.atlasGridChoice===grid)));
    timeLinks.forEach(link=>{
      const timePass=observations.find(item=>item.date===link.dataset.timeDate),timeTile=timePass?.tiles.find(item=>item.grid===grid);
      if(!timePass||!timeTile){link.removeAttribute("aria-current");link.setAttribute("aria-disabled","true");return;}
      link.removeAttribute("aria-disabled");
      link.toggleAttribute("aria-current",timePass.date===date);
      if(timePass.date===date)link.setAttribute("aria-current","date");
      const pct=timeTile.visible/timeTile.sampled*100,valueLabel=share(timeTile);
      const shareNode=link.querySelector("[data-atlas-time-share]"),detailNode=link.querySelector("[data-atlas-time-detail]"),fill=link.querySelector("[data-atlas-time-fill]");
      if(shareNode)shareNode.textContent=valueLabel+" visible";
      if(detailNode)detailNode.textContent=count.format(timeTile.visible)+" of "+count.format(timeTile.sampled)+" sampled centres · "+grid;
      if(fill)fill.style.width=pct+"%";
      link.setAttribute("aria-label","Select "+timePass.label+": "+valueLabel+" of sampled centres had a usable surface view in "+grid+", "+count.format(timeTile.visible)+" of "+count.format(timeTile.sampled)+" centres.");
      link.href="/atlas/geta?grid="+encodeURIComponent(grid)+"&date="+encodeURIComponent(timePass.date)+"&observation="+encodeURIComponent(timeTile.observationId)+"#obs-"+encodeURIComponent(timeTile.observationId);
    });
    text("[data-atlas-time-live]","Selected "+pass.label+" · "+grid+" · "+value+" of "+count.format(tile.sampled)+" sampled centres had a usable surface view.");
    text("[data-atlas-share]",value);text("[data-sheet-share]",pass.label+" · "+value);text("[data-atlas-visible]",count.format(tile.visible));text("[data-atlas-unassessed]",count.format(tile.sampled-tile.visible));text("[data-atlas-vegetation]",count.format(tile.vegetation));
    text("[data-atlas-denominator]",count.format(tile.visible)+" of "+count.format(tile.sampled)+" sampled centres · "+grid);
    updateEvidenceXray(pass,tile);
    document.querySelector("[data-atlas-ring]").style.setProperty("--atlas-share",tile.visible/tile.sampled*100+"%");
    text("[data-atlas-meaning-title]",tile.visible===0?"The sampled ground remained unassessed.":tile.visible/tile.sampled<.01?"Almost no usable view.":"A partial view of the landscape.");
    text("[data-atlas-meaning]",tile.visible===0?"This pass did not classify usable surface in the sample. Ground conditions remain unknown.":count.format(tile.sampled-tile.visible)+" centres remained unassessed. Usable coverage alone does not establish forest loss.");
    const context=images[grid+":"+date];
    text("[data-atlas-image-title]",context?"Matched historical image":"Matching imagery unavailable");
    text("[data-atlas-image-state]",context?pass.label+" · "+context.scene+" · native 10 m true-colour context. Classification counts use 20 m centres.":"No published image crop matches "+grid+" on "+pass.label+". The coverage counts remain available.");
    document.querySelectorAll("[data-atlas-laboratory]").forEach(link=>{link.href="/visibility?observation="+encodeURIComponent(tile.observationId)+"&grid="+encodeURIComponent(grid)+"&date="+encodeURIComponent(date);link.hidden=false;});
    imageButton.disabled=!context || !mapReady;imageButton.setAttribute("aria-pressed",String(Boolean(context)&&imageVisible));
    host.dataset.selectedGrid=grid;host.dataset.selectedDate=date;
    if(mapReady)updateImage();
    if(announce)writeLocation();
  }
  if(valid){
    const grids=document.querySelector("[data-atlas-grid]");
    observations[0].tiles.forEach(tile=>{const button=document.createElement("button");button.type="button";button.dataset.atlasGridChoice=tile.grid;button.textContent=tile.grid;button.addEventListener("click",()=>{unavailableRequest=null;grid=tile.grid;update(true);});grids.append(button);});
    compactDate.replaceChildren();
    [...observations].reverse().forEach(pass=>{const option=document.createElement("option");option.value=pass.date;option.textContent=pass.label;dateInput.append(option);compactDate.append(option.cloneNode(true));});
    compactDate.disabled=false;
    dateInput.addEventListener("change",()=>{unavailableRequest=null;date=dateInput.value;update(true);});
    compactDate.addEventListener("change",()=>{unavailableRequest=null;date=compactDate.value;update(true);});
    timeLinks.forEach(link=>link.addEventListener("click",event=>{
      if(event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;
      const next=observations.find(item=>item.date===link.dataset.timeDate);
      if(!next||!next.tiles.some(item=>item.grid===grid))return;
      event.preventDefault();unavailableRequest=null;date=next.date;update(true);
    }));
    document.querySelector("[data-atlas-selection]").hidden=false;
    readLocation();update();window.addEventListener("popstate",()=>{readLocation();update();});
  } else message("Observation selection is unavailable. You can still explore the research geometry and open the report.");
  function imageCorners(){const corners=geo?.image_corners;return Array.isArray(corners)&&corners.length===4&&corners.every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite))?corners:null;}
  function updateImage(){
    if(!mapReady)return;
    if(map.getLayer("observation-image"))map.removeLayer("observation-image");
    if(map.getSource("observation-image"))map.removeSource("observation-image");
    const context=images[grid+":"+date],corners=imageCorners();
    if(!context||!imageVisible||!corners)return;
    map.addSource("observation-image",{type:"image",url:context.src,coordinates:corners});
    map.addLayer({id:"observation-image",type:"raster",source:"observation-image",paint:{"raster-opacity":.9,"raster-resampling":"nearest","raster-fade-duration":0}},"research-outline");
  }
  function resetView(){if(!mapReady)return;map.fitBounds([[geo.research_bounds[0],geo.research_bounds[1]],[geo.research_bounds[2],geo.research_bounds[3]]],{padding:{top:100,bottom:130,left:70,right:70},maxZoom:12.9,pitch:terrainActive?48:0,bearing:terrainActive?-18:0,duration:reduced?0:700});}
  function drawFallback(){
    const relief=geo?.relief, coordinates=relief?.coordinates;
    if(!relief?.url?.startsWith("/assets/")||!Array.isArray(coordinates)||coordinates.length!==4)return false;
    const svg=document.querySelector(".atlas-reference"), ns="http://www.w3.org/2000/svg";
    const west=coordinates[0][0],east=coordinates[1][0],north=coordinates[0][1],south=coordinates[2][1];
    const merc=lat=>Math.log(Math.tan(Math.PI/4+lat*Math.PI/360));
    const point=(lon,lat)=>[(lon-west)/(east-west)*512,(merc(north)-merc(lat))/(merc(north)-merc(south))*512];
    const box=geo.research_bounds, topLeft=point(box[0],box[3]),bottomRight=point(box[2],box[1]);
    const node=(tag,attrs={},text)=>{const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([key,value])=>n.setAttribute(key,String(value)));if(text)n.textContent=text;return n;};
    svg.replaceChildren(node("title",{id:"reference-title"},"Actual regional elevation context around the provisional Geta research rectangle"),node("desc",{id:"reference-desc"},"Historical elevation-coloured shaded relief. Colours show height, not forest cover. The outlined rectangle is the published research extent, not an official forest boundary. Drag to pan; use arrow keys, plus and minus, or the map buttons to navigate."));
    const raster=node("image",{href:relief.url,x:0,y:0,width:512,height:512,preserveAspectRatio:"none"});
    raster.addEventListener("error",()=>message("Regional relief could not load. The research extent and dated evidence remain available."));
    svg.append(raster,node("rect",{x:topLeft[0],y:topLeft[1],width:bottomRight[0]-topLeft[0],height:bottomRight[1]-topLeft[1],fill:"#8ce4bd0d",stroke:"#8ce4bd","stroke-width":1.5,"vector-effect":"non-scaling-stroke"}));
    svg.style.touchAction="none";svg.style.cursor="grab";svg.tabIndex=0;
    fallbackHome={x:(topLeft[0]+bottomRight[0])/2-90,y:(topLeft[1]+bottomRight[1])/2-90,size:180};fallbackView={...fallbackHome};fallbackReady=true;paintFallback();
    let drag=null;
    svg.addEventListener("pointerdown",event=>{if(event.button!==0)return;drag={x:event.clientX,y:event.clientY,view:{...fallbackView}};svg.setPointerCapture(event.pointerId);svg.style.cursor="grabbing";});
    svg.addEventListener("pointermove",event=>{if(!drag)return;const bounds=svg.getBoundingClientRect(), scale=fallbackView.size/Math.min(bounds.width,bounds.height);fallbackView.x=drag.view.x-(event.clientX-drag.x)*scale;fallbackView.y=drag.view.y-(event.clientY-drag.y)*scale;paintFallback();});
    const end=()=>{drag=null;svg.style.cursor="grab";};svg.addEventListener("pointerup",end);svg.addEventListener("pointercancel",end);
    svg.addEventListener("keydown",event=>{const delta=fallbackView.size*.1;if(event.key==="ArrowLeft")fallbackView.x-=delta;else if(event.key==="ArrowRight")fallbackView.x+=delta;else if(event.key==="ArrowUp")fallbackView.y-=delta;else if(event.key==="ArrowDown")fallbackView.y+=delta;else if(["+","="].includes(event.key)){zoomFallback(.75);event.preventDefault();return;}else if(event.key==="-"){zoomFallback(1.3);event.preventDefault();return;}else return;event.preventDefault();paintFallback();});
    return true;
  }
  function paintFallback(){if(!fallbackView)return;fallbackView.x=Math.max(0,Math.min(512-fallbackView.size,fallbackView.x));fallbackView.y=Math.max(0,Math.min(512-fallbackView.size,fallbackView.y));document.querySelector(".atlas-reference").setAttribute("viewBox",fallbackView.x+" "+fallbackView.y+" "+fallbackView.size+" "+fallbackView.size);}
  function zoomFallback(factor){if(!fallbackReady)return;const size=Math.max(45,Math.min(512,fallbackView.size*factor));fallbackView.x+=(fallbackView.size-size)/2;fallbackView.y+=(fallbackView.size-size)/2;fallbackView.size=size;paintFallback();}
  let terrainAttempt=0, stopTerrainWait=null;
  function cancelTerrainWait(){
    if(stopTerrainWait)stopTerrainWait();
    stopTerrainWait=null;
  }
  function renderScale(terrain){
    // Bound the backing buffer, especially on high-density phones. Elevation
    // tiles and the observed 10 m image itself stay at their original resolution.
    const pixels=Math.max(1,host.clientWidth*host.clientHeight);
    return Math.min(window.devicePixelRatio||1,Math.sqrt((terrain?360000:1200000)/pixels));
  }
  function terrainOff(note){
    cancelTerrainWait();
    terrainAttempt++;
    host.dataset.terrain="off";
    host.removeAttribute("aria-busy");
    terrainActive=false;terrainButton.setAttribute("aria-pressed","false");terrainButton.textContent="3D terrain";
    if(mapReady){map.setTerrain(null);map.setPixelRatio(renderScale(false));map.easeTo({pitch:0,bearing:0,duration:reduced?0:450});}
    text("[data-map-view-label]","2D geographic context · Kenya");if(note)message(note);
  }
  function fallback(note){
    cancelTerrainWait();
    terrainAttempt++;
    host.dataset.terrain="unavailable";
    host.removeAttribute("aria-busy");
    terrainButton.setAttribute("aria-pressed","false");
    root.classList.remove("atlas-ready");host.dataset.ready="false";document.querySelector("[data-atlas-controls]").hidden=true;
    mapReady=false;terrainActive=false;message(note);if(map){try{map.remove();}catch(_){}map=null;}host.replaceChildren();host.hidden=true;
    if(!fallbackReady)drawFallback();
    if(fallbackReady){document.querySelector("[data-atlas-controls]").hidden=false;terrainButton.disabled=true;terrainButton.textContent="2D context";imageButton.hidden=true;document.querySelector("[data-atlas-fallback]").hidden=true;text("[data-map-view-label]","2D local relief · Approx. 153 m source spacing. Colours show height, not vegetation. Drag or use arrow keys to pan.");}
  }
  document.querySelectorAll("[data-map-zoom]").forEach(button=>button.addEventListener("click",()=>{if(mapReady)button.dataset.mapZoom==="in"?map.zoomIn({duration:reduced?0:250}):map.zoomOut({duration:reduced?0:250});else zoomFallback(button.dataset.mapZoom==="in"?.75:1.3);}));
  document.querySelector("[data-map-reset]").addEventListener("click",()=>{if(mapReady)resetView();else if(fallbackReady){fallbackView={...fallbackHome};paintFallback();}});
  imageButton.addEventListener("click",()=>{imageVisible=!imageVisible;imageButton.setAttribute("aria-pressed",String(imageVisible));updateImage();});
  terrainButton.addEventListener("click",()=>{
    if(!mapReady||!terrainQualified)return;
    if(terrainActive){terrainOff("");message("");return;}
    if(!map.getSource("regional-elevation")){
      const terrain=geo.terrain;
      map.addSource("regional-elevation",{type:"raster-dem",tiles:terrain.tiles,tileSize:terrain.tileSize||256,encoding:terrain.encoding,minzoom:terrain.minzoom,maxzoom:terrain.maxzoom,bounds:terrain.bounds,attribution:terrain.attribution});
    }
    const attempt=++terrainAttempt;
    terrainActive=true;
    terrainButton.setAttribute("aria-pressed","true");terrainButton.textContent="2D view";
    host.dataset.terrain="loading";
    host.setAttribute("aria-busy","true");
    message("Loading local elevation. You can return to 2D at any time.");
    const current=map;
    const ready=()=>{
      if(attempt!==terrainAttempt||!mapReady||map!==current||!terrainActive)return;
      if(!current.getTerrain()||!current.isSourceLoaded("regional-elevation"))return;
      cancelTerrainWait();
      host.dataset.terrain="ready";
      host.removeAttribute("aria-busy");
      text("[data-map-view-label]","3D elevation context · 1× elevation scale");
      message("Terrain shows elevation. The satellite image and coverage counts keep their own dates and resolution.");
    };
    try{
      current.setPixelRatio(renderScale(true));
      current.setTerrain({source:"regional-elevation",exaggeration:1});
      current.easeTo({pitch:48,bearing:-18,duration:reduced?0:700});
      // A failed tile or a driver stalled on a frame must not leave a permanent spinner.
      const limit=setTimeout(()=>{
        if(attempt===terrainAttempt&&terrainActive&&map===current){
          terrainOff("Terrain took too long. You can retry or keep exploring in 2D.");
        }
      },30000);
      stopTerrainWait=()=>{clearTimeout(limit);current.off("idle",ready);};
      current.on("idle",ready);
    }catch(_){
      terrainOff("Terrain could not start. The 2D map and the dated evidence remain available.");
    }
  });
  async function loadLibrary(){
    return import("/assets/maplibre-gl.mjs");
  }
  async function start(){
    const loadingMessage="Loading local geographic context… The dated evidence remains available below.";
    if(valid)message(loadingMessage);
    let deadline;
    let expired=false;
    const stop=note=>{
      if(expired)return;
      expired=true;
      clearTimeout(deadline);
      fallback(note);
    };
    try{
      // Start the two independent local downloads together. Keep the text and SVG
      // usable if a device cannot build the WebGL context.
      deadline=setTimeout(()=>stop("Interactive geography took too long. The local reference and dated report are still available."),30000);
      const [response,library]=await Promise.all([
        fetch("/assets/geta-geography.json",{credentials:"omit",cache:"force-cache",signal:AbortSignal.timeout(30000)}),
        loadLibrary().catch(()=>null)
      ]);
      if(!response.ok)throw new Error("Geographic context unavailable");
      geo=await response.json();
      if(expired)return;
      clearTimeout(deadline);
      const bounds=geo.research_bounds;
      if(!Array.isArray(bounds)||bounds.length!==4||bounds.some((v,i)=>v!==[36.60,-.49,36.63,-.46][i]))throw new Error("Research geometry mismatch");
      drawFallback();
      if(!library || (typeof library.supported==="function"&&!library.supported()))throw new Error("WebGL unavailable");
      if(typeof library.setWorkerCount==="function")library.setWorkerCount(1);
      if(typeof library.setMaxParallelImageRequests==="function")library.setMaxParallelImageRequests(4);
      if(typeof library.setWorkerUrl==="function")library.setWorkerUrl("/assets/maplibre-gl-worker.mjs");
      const rectangle={type:"Feature",properties:{label:"Provisional Geta research rectangle"},geometry:{type:"Polygon",coordinates:[[[bounds[0],bounds[1]],[bounds[2],bounds[1]],[bounds[2],bounds[3]],[bounds[0],bounds[3]],[bounds[0],bounds[1]]]]}};
      const sources={research:{type:"geojson",data:rectangle}};
      const layers=[{id:"background",type:"background",paint:{"background-color":"#0b2118"}}];
      if(geo.context?.type==="FeatureCollection"){
        sources.geographic={type:"geojson",data:geo.context};layers.push({id:"geographic-fill",type:"fill",source:"geographic",paint:{"fill-color":"#18392a","fill-opacity":.6}},{id:"geographic-lines",type:"line",source:"geographic",paint:{"line-color":"#64836b","line-width":1,"line-opacity":.65}});
      }
      if(geo.relief?.url?.startsWith("/assets/")&&Array.isArray(geo.relief.coordinates)&&geo.relief.coordinates.length===4){
        sources["regional-relief"]={type:"image",url:geo.relief.url,coordinates:geo.relief.coordinates};
        layers.push({id:"regional-relief",type:"raster",source:"regional-relief",paint:{"raster-opacity":.9,"raster-fade-duration":0}});
      }
      const terrain=geo.terrain;
      terrainQualified=Boolean(terrain&&Array.isArray(terrain.tiles)&&terrain.tiles.length&&terrain.tiles.every(url=>typeof url==="string"&&url.startsWith("/assets/"))&&terrain.attribution&&["terrarium","mapbox"].includes(terrain.encoding));
      // Elevation tiles are requested only when the visitor enables terrain.
      layers.push({id:"research-fill",type:"fill",source:"research",paint:{"fill-color":"#8ce4bd","fill-opacity":.07}},{id:"research-outline",type:"line",source:"research",paint:{"line-color":"#8ce4bd","line-width":2,"line-opacity":.95}});
      const viewBounds=terrainQualified&&Array.isArray(terrain.bounds)&&terrain.bounds.length===4?[[terrain.bounds[0],terrain.bounds[1]],[terrain.bounds[2],terrain.bounds[3]]]:[[36.2,-.71],[36.92,.01]];
      // Bound GPU memory on dense screens. Normal desktop pixel density stays intact.
      const ratio=renderScale(false);
      map=new library.Map({container:host,pixelRatio:ratio,style:{version:8,sources,layers},center:[(bounds[0]+bounds[2])/2,(bounds[1]+bounds[3])/2],maxBounds:viewBounds,zoom:12,bearing:0,pitch:0,maxZoom:15,minZoom:9.5,attributionControl:{compact:true},renderWorldCopies:false,fadeDuration:0});
      deadline=setTimeout(()=>{if(!mapReady)stop("Interactive geography took too long. The local reference and dated report are still available.");},30000);
      map.on("load",()=>{
        if(expired)return;
        clearTimeout(deadline);mapReady=true;host.dataset.ready="true";root.classList.add("atlas-ready");document.querySelector("[data-atlas-controls]").hidden=false;
        terrainButton.disabled=!terrainQualified;terrainButton.title=terrainQualified?"Use the documented local elevation model":"3D terrain is unavailable; 2D geography remains available";
        if(!terrainQualified)terrainButton.textContent="2D context";
        map.addControl(new library.ScaleControl({maxWidth:100,unit:"metric"}),"bottom-left");
        resetView();update();text("[data-map-view-label]","2D geographic context · Drag to pan, scroll to zoom");
        if(document.querySelector("[data-map-message]").textContent===loadingMessage)message("");
        if(valid)archive.open=false;
      });
      map.on("click","research-fill",()=>{new library.Popup({closeOnClick:true,maxWidth:"22rem"}).setLngLat([(bounds[0]+bounds[2])/2,(bounds[1]+bounds[3])/2]).setText("Provisional Geta research rectangle. This geographic extent supports the published research sample; it is not an official forest boundary.").addTo(map);});
      map.on("mouseenter","research-fill",()=>{map.getCanvas().style.cursor="pointer";});map.on("mouseleave","research-fill",()=>{map.getCanvas().style.cursor="";});
      map.on("error",event=>{
        if(event.sourceId==="regional-elevation"){terrainQualified=false;terrainButton.disabled=true;terrainOff("Elevation context could not load. The atlas remains available in 2D.");}
        else if(event.sourceId==="observation-image"){text("[data-atlas-image-state]","The matching image could not load. The dated coverage counts remain available.");}
      });
      map.getCanvas().addEventListener("webglcontextlost",event=>{event.preventDefault();stop("The graphics context was lost. The geographic reference and complete dated report remain available.");});
    }catch(_){console.warn("Atlas initialization unavailable", _.message);stop("Interactive geography is unavailable on this device. Use the geographic reference and complete observation report below.");}
  }
  start();
})();

// Copy a stable Environmental Memory deep link when the browser allows it.
(() => {
  "use strict";
  const buttons = document.querySelectorAll("[data-copy-memory-link]");
  if (!navigator.clipboard?.writeText || !window.isSecureContext) return;
  buttons.forEach(button => {
    button.hidden = false;
    button.addEventListener("click", async () => {
      const status = button.parentElement.querySelector("[data-copy-memory-status]");
      try {
        const url = new URL(button.dataset.copyHref, location.origin);
        await navigator.clipboard.writeText(url.href);
        if (status) status.textContent = "Exact record link copied.";
      } catch (_) {
        if (status) status.textContent = "Copy failed. Select and copy the address-bar link instead.";
      }
    });
  });
})();
