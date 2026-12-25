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
  const pct = (a, b) => a > 0 && a / b < .001 ? "<0.1%" : (100 * a / b).toFixed(1) + "%";
  const title = i => zones[i] + (i ? " · block " + i : "");
  const choices = ["best", "prev", "older", "long"];
  const views = ["first", "end", "joint", "last"];
  const canvas = document.querySelector("canvas");
  const ctx = canvas.getContext("2d");
  const colors = ["#427eae", "#86c8ff", "#d2edff"];
  const patterns = ["dots", "horizontal lines", "solid blue"];
  const boxes = Array.from({length:10}, () => []);
  for (let i = 0; i < n; i++) {
    const x = i % width, y = Math.floor(i / width);
    boxes[0].push(i);
    boxes[1 + Number(x >= 56) + Number(x >= 111) + 3 * (Number(y >= 55) + Number(y >= 111))].push(i);
  }
  let zone = 0, mode = "best", selectedPairKey = "", view = "joint", target = "";
  const sum = test => boxes[zone].reduce((total, i) => total + Number(test(i)), 0);

  function compare(a, b) {
    return {
      a, b, count: sum(i => masks[a][i] && masks[b][i]),
      label: dates[a] + "–" + day(b), gap: dates[b] - dates[a]
    };
  }

  const pairKey = pair => String(pair.a) + String(pair.b);

  function latestAt(i, anchor) {
    for (let j = anchor; j >= 0 && dates[anchor] - dates[j] <= 7; j--) {
      if (masks[j][i]) return j;
    }
    return -1;
  }

  // The same selection drives the map, visible text, announcement and saved summary.
  function selection() {
    const prev = compare(1, 2), long = compare(0, 2), older = compare(0, 1);
    const best = long.count > prev.count ? long : prev;
    const options = {best, prev, long, older};
    const pair = [prev, long, older].find(item => pairKey(item) === selectedPairKey) ||
      options[mode] || best;
    selectedPairKey = pairKey(pair);
    mode = pairKey(pair) === pairKey(best) ? "best" :
      pairKey(pair) === pairKey(prev) ? "prev" :
      pairKey(pair) === pairKey(long) ? "long" : "older";
    const total = boxes[zone].length;
    const single = masks.map(mask => sum(i => mask[i]));
    const source = view === "end" ? pair.b : pair.a;
    const photo = $("photo" + source);
    const missing = !photo || (photo.complete && !photo.naturalWidth);
    const last = view === "last" ? Int8Array.from({length:n}, (_, i) => latestAt(i, pair.b)) : null;
    const history = [];
    let unseen = 0;
    if (last) {
      const counts = [0, 0, 0];
      for (const i of boxes[zone]) {
        if (last[i] < 0) unseen++;
        else counts[last[i]]++;
      }
      for (let j = pair.b; j >= 0; j--) history.push({day: j, count: counts[j]});
    }
    return {options, pair, total, single, source, missing, last, history, unseen};
  }

  function describe({pair, total, single, source, missing, last, history, unseen}) {
    const denominator = format(total);
    const count = value => format(value) + " of " + denominator + " points";
    const end = day(pair.b);
    const photoNote = missing ? "Image unavailable for " + day(source) + ". " : "";
    if (last) {
      const seen = total - unseen;
      const coverage = seen ? pct(seen, total) + " seen at least once" : "No usable view";
      return {
        dates: "Through " + end,
        stamp: "Last seen · " + end + " 2026",
        heading: coverage,
        detail: count(seen) + " had a usable view from " + day(0) + " to " + end + ".",
        context: unseen ? format(unseen) + " points had no usable date in this window." : "",
        key: "Last usable date by pattern. " + history.map(row => day(row.day) + " · " +
          patterns[row.day]).join(", ") + ". Diagonal stripes mark gaps.",
        distribution: history.map(row => day(row.day) + " · " + format(row.count)).join(", ")
      };
    }
    if (view === "joint") {
      let context = "";
      if (pair.count === 0 && single[0] === total) {
        context = "On " + day(0) + " alone, all " + denominator + " points were usable.";
      } else if (pair.count !== single[pair.b]) {
        context = "On " + end + " alone, " + format(single[pair.b]) + " points (" +
          pct(single[pair.b], total) + ") were usable.";
      }
      return {
        dates: dates[pair.a] + " and " + end,
        stamp: pair.label + " 2026 · Both dates",
        heading: pair.count ? pct(pair.count, total) + " shared coverage" : "No shared view",
        detail: count(pair.count) + " were usable on both dates.",
        context,
        key: "Blue marks points usable twice. Stripes mark gaps. These colours cannot establish forest loss." +
          (missing ? " " + photoNote.trim() : "")
      };
    }
    const value = single[source];
    return {
      dates: day(source),
      stamp: day(source) + " 2026" + (missing ? " · Image unavailable" : " · True colour"),
      heading: value ? pct(value, total) + " usable on " + day(source) : "No usable view",
      detail: count(value) + " were usable on " + day(source) + ".",
      context: "",
      key: photoNote + (missing ? "The count comes from the classification grid." :
        "The colour image shows the scene. The classification grid supplies the count.")
    };
  }

  function draw({pair, source, missing, last}, result) {
    const joint = view === "joint";
    records.forEach((_, i) => {
      const photo = $("photo" + i);
      if (photo) photo.hidden = Boolean(last) || missing || i !== source;
    });
    $("stamp").textContent = result.stamp;
    $("hint").textContent = result.key;
    $("hint").dataset.layer = view;
    canvas.hidden = !joint && !last;
    if (canvas.hidden || !ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (let i = 0; i < n; i++) {
      const x = i % width, y = Math.floor(i / width);
      const k = last ? last[i] : (masks[pair.a][i] && masks[pair.b][i] ? 2 : -1);
      if (k < 0) {
        ctx.fillStyle = (x + y) % 5 === 0 ? "#8397a9" : "#182734e3";
      } else if (!last) {
        ctx.fillStyle = "#39aaffbf";
      } else if (k === 0 && x % 5 === 0 && y % 5 === 0) {
        ctx.fillStyle = "#caefff";
      } else if (k === 1 && y % 5 === 0) {
        ctx.fillStyle = "#346b97";
      } else {
        ctx.fillStyle = colors[k];
      }
      ctx.fillRect(x * 2, y * 2, 2, 2);
    }
  }

  function renderHistory({pair, history, unseen, total}) {
    document.querySelector(".history").hidden = view !== "last";
    $("history").replaceChildren();
    if (view !== "last") return;
    $("cutoff").textContent = "Last usable date through " + day(pair.b);
    for (const {day: index, count} of history) {
      const row = document.createElement("div");
      row.style.setProperty("--swatch", colors[index]);
      row.dataset.dateIndex = index;
      row.innerHTML = '<div class="track-label"><span>' + day(index) + '</span><span>' +
        format(count) + ' · ' + pct(count, total) + '</span></div>' +
        '<div class="track" aria-hidden="true"><div style="width:' + 100 * count / total + '%"></div></div>';
      $("history").append(row);
    }
    $("unknown").textContent = unseen ? "Each point is counted once on its last usable date." :
      "Seen at least once during this window";
  }

  function choicesText({options, total}) {
    const {best, prev, long, older} = options;
    const tie = prev.count === long.count;
    const end = day(best.b);
    const earlier = day(older.b);
    const daysBack = dates[best.b] - dates[older.b];
    const change = daysBack === 2 ? "two days earlier" : daysBack + " days earlier";
    $("explain").textContent = "Shared points out of " + format(total);
    for (const id of choices) {
      const pair = options[id], button = $(id);
      button.hidden = id !== "best" && pairKey(pair) === pairKey(best);
      button.setAttribute("aria-pressed", !button.hidden && pairKey(pair) === selectedPairKey);
      if (button.hidden) continue;
      const caption = id === "older"
        ? (older.count > best.count ? "Most shared · ends " + change : "Ends " + earlier)
        : tie ? "Tied for " + end + (id === "best" ? " · closer date" : "")
        : id === "best" ? "Most shared for " + end : "Ends " + end;
      const label = pair.count ? caption : "No shared points";
      button.innerHTML = '<span class="pair-date">' + pair.label + '</span>' +
        '<span class="pair-count"><strong>' + format(pair.count) + '</strong> <span>points</span>' +
        '<span class="share">' + pct(pair.count, total) + '</span></span>' +
        '<span class="pair-note">' + label + '</span>' +
        '<span class="track" aria-hidden="true"><span style="width:' + 100 * pair.count / total + '%"></span></span>';
      button.setAttribute("aria-label", pair.label + ", " + format(pair.count) + " shared points, " +
        pct(pair.count, total) + ". " + label + ". " + pair.gap + " days apart.");
    }
    if (!best.count && !older.count) {
      $("trade").textContent = "None of the three pairs has usable points in common here.";
      return;
    }
    const byEnd = !best.count ? "Neither pair ending " + end + " shares any points." :
      tie ? "Both pairs ending " + end + " tie at " + format(best.count) + " shared points." :
      "To include " + end + ", " + best.label + " gives the most shared points (" + format(best.count) + ").";
    const alternative = older.label + " shares " + format(older.count) + " points and ends " + change + ".";
    $("trade").textContent = mode === "older"
      ? "This pair ends " + change + " and leaves out " + end + ". " + byEnd
      : byEnd + " " + alternative;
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
    const exact = on<0 ? "No observation was acquired on " + when + " Dec 2026." :
      format(sum(i=>masks[on][i])) + " points were usable on " + day(on) + ".";
    const beforeDates = before.map(day).join(" and ");
    const afterDates = after.map(day).join(" and ");
    const coverage = before.length && after.length
      ? format(both) + " of " + format(boxes[zone].length) + " points were usable on at least one earlier pass (" +
        beforeDates + ") and at least one later pass (" + afterDates + ")."
      : !before.length
        ? "The fixed study has no observation before " + when + " Dec."
        : "The fixed study has no observation after " + when + " Dec.";
    const selected = "Your selected " + pair.label + " pair " +
      (pair.count ? "shares " + format(pair.count) + " points." : "has 0 shared points.");
    return when + " Dec 2026 · " + exact + " " + coverage + " " + selected +
      " These observations cannot establish whether the surface changed on " + when + " Dec.";
  }

  function fragment(pair) {
    return "#block=" + zone + "&pair=" + pair.a + pair.b + "&pick=" + mode +
      "&view=" + view + (target ? "&day=" + target : "");
  }
  function render(push = false, expected = "") {
    const state = selection();
    const {pair} = state;
    const result = describe(state);
    $("target").max = records[pair.b].date;
    $("target").setCustomValidity("");
    if (target && target > $("target").max) target = "";
    const hash = fragment(pair);
    const invalid = Boolean(expected && hash !== expected);
    $("fallback").hidden = true;
    $("selection-error").hidden = !invalid;
    $("explore").hidden = invalid;
    if (invalid) return;

    if (push && location.hash !== hash) {
      const prefix = location.protocol === "file:" ? "" : "?v=" + version;
      history.pushState(null, "", prefix + hash);
    }
    $("place").value = zone;
    $("target").value = target;
    document.querySelectorAll(".zone").forEach(button => {
      button.setAttribute("aria-pressed", Number(button.dataset.zone) === zone);
    });
    $("zones").classList.toggle("selected", zone !== 0);
    document.querySelectorAll("[data-view]").forEach(button => {
      const layer = button.dataset.view;
      button.setAttribute("aria-pressed", layer === view);
      if (layer === "first" || layer === "end") {
        const date = day(layer === "first" ? pair.a : pair.b);
        button.textContent = date;
        button.setAttribute("aria-label", "Photo on " + date);
      }
    });

    const scope = title(zone) + " · " + result.dates + " 2026";
    $("scope").textContent = scope;
    $("answer").textContent = result.heading;
    $("sentence").textContent = result.detail;
    $("context").hidden = !result.context;
    $("context").textContent = result.context;
    draw(state, result);
    renderHistory(state);
    choicesText(state);

    $("check").textContent = checkTarget(pair);
    if (target) $("question").open = true;
    if (push && mode === "older" && !target) $("question").open = false;

    const parts = [scope + ".", result.heading + ".", result.detail, result.context];
    if (result.distribution) {
      parts.push("Last usable dates through " + day(pair.b) + ". " + result.distribution + ".");
    } else if (view !== "joint") {
      parts.push("Selected pair " + pair.label + ".");
    }
    if (target) parts.push($("check").textContent);
    const description = parts.filter(Boolean).join(" ");
    const spoken = description + " " + result.key;
    if ($("announce").textContent !== spoken) $("announce").textContent = spoken;
    $("summary").textContent = "Geta research area, Kenya · " + description + " " + result.key +
      " " + document.querySelector(".limit").textContent + " Contains modified Copernicus Sentinel data [2026]." +
      " Study " + version + ". " + frame.area + " · " + model.method + ".";
    if (model.share) {
      const url = location.origin + location.pathname + "?v=" + version + hash;
      $("copied").textContent = "";
      $("copy").onclick = async () => {
        try {
          await navigator.clipboard.writeText($("summary").textContent + "\n" + url);
          $("copied").textContent = "Summary and exact link copied.";
        } catch {
          $("copied").textContent = url;
        }
      };
    }
  }

  function restore() {
    const p = new URLSearchParams(location.hash.slice(1));
    zone = Number(p.get("block"));
    if (!Number.isInteger(zone) || zone < 0 || zone > 9) zone = 0;
    mode = choices.includes(p.get("pick")) ? p.get("pick") : "best";
    selectedPairKey = ["02", "12", "01"].includes(p.get("pair")) ? p.get("pair") : "";
    view = views.includes(p.get("view")) ? p.get("view") : "joint";
    target = /^2026-12-(1[3-9]|20)$/.test(p.get("day")) ? p.get("day") : "";
    render(false, location.hash);
  }

  function select(i) {
    zone = i;
    render(true);
  }

  $("place").onchange = event => select(Number(event.target.value));
  document.querySelectorAll(".zone").forEach(button => {
    button.onclick = () => select(Number(button.dataset.zone));
  });
  document.querySelectorAll("[data-view]").forEach(button => {
    button.onclick = () => {
      view = button.dataset.view;
      render(true);
    };
  });
  for (const id of choices) {
    $(id).onclick = () => {
      selectedPairKey = pairKey(selection().options[id]);
      mode = id;
      if (view !== "last") view = "joint";
      render(true);
    };
  }
  $("target").onchange = event => {
    if (!event.target.validity.valid) {
      event.target.reportValidity();
      event.target.value = target;
      return;
    }
    target = event.target.value;
    render(true);
  };
  document.querySelectorAll("#frame img").forEach(photo => {
    photo.onerror = () => {
      if (!$("explore").hidden && !photo.hidden) render();
    };
  });
  window.addEventListener("hashchange", restore);
  restore();
})();
