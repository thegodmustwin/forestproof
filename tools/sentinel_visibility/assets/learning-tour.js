(() => {
  "use strict";

  const helpToggle = document.querySelector("[data-fp-help-toggle]");
  const helpPanel = document.getElementById("fp-learning-panel");
  const card = document.querySelector("[data-fp-tour-card]");
  if (!helpToggle || !helpPanel || !card) return;

  const title = card.querySelector("[data-fp-tour-heading]");
  const copy = card.querySelector("[data-fp-tour-copy]");
  const progress = card.querySelector("[data-fp-tour-progress]");
  const startButtons = [...document.querySelectorAll("[data-fp-tour-start]")];
  const backButton = card.querySelector("[data-fp-tour-back]");
  const nextButton = card.querySelector("[data-fp-tour-next]");
  const skipButton = card.querySelector("[data-fp-tour-skip]");
  const closeButton = card.querySelector("[data-fp-tour-close]");
  helpToggle.hidden = false;
  document.querySelector(".fp-home-tour-prompt")?.removeAttribute("hidden");
  const route = window.location.pathname.replace(/\/$/, "") || "/";
  const nextPage = {
    "/welcome": { href: "/atlas/geta", label: "Open the Geta Atlas" },
    "/atlas/geta": { href: "/visibility", label: "Explore dated observations" },
    "/visibility": { href: "/tour", label: "Walk through real observations" },
    "/tour": { href: "/research", label: "See how the method was tested" },
    "/research": { href: "/guide", label: "Read the complete product guide" },
    "/discovery": { href: "/atlas/geta", label: "Open the Geta Atlas" },
    "/study/geta": { href: "/atlas/geta", label: "Open the Geta Atlas" },
  }[route] || null;
  const pageSteps = {
    "/welcome": [
      ["#hero-title", "What ForestProof is for", "It helps people follow an environmental observation into evidence, a human review, a recorded response and a dated follow-up. The public Geta pages show satellite visibility. They do not issue live forest-loss alerts."],
      [".hero-actions", "Choose a starting point", "Open the dated Geta comparison to inspect coverage, or open the Atlas to locate the provisional research area. Both are public and use dated source material."],
      [".planet-stage", "Find the place", "The Earth image is a historical composite for orientation. The marker points to a provisional Geta research rectangle in Kenya. It is not an official forest boundary or a live monitoring boundary."],
      [".observation-lab", "Compare real dated examples", "Choose a date. Each image is a real Sentinel-2 source crop from that date. Cloud and shadow can hide the ground, so the first question is whether a view is usable."],
      [".coverage-reading", "Understand the percentage", "23.2% means 6,424 of 27,722 sampled cell centres were usable on 8 November. It describes this image and sample. It does not mean 23.2% of the forest changed or is healthy."],
      [".case-summary", "Follow a real observation", "This read-only walkthrough uses actual Sentinel-2 study measurements. It does not invent a case, decision, response or follow-up."],
      [".research-tease", "See why validation matters", "The historical radar experiment was checked against a documented fire and matched control cells. It shows a method's limits; it is not a current alert service."],
    ],
    "/atlas/geta": [
      [".atlas-intro", "Orient yourself", "This Atlas locates the provisional Geta research rectangle in Kenya. The area is for research and is not an official forest boundary."],
      [".atlas-map-badge", "Read the map as location context", "The map helps locate the research area and selected observation. A map view or elevation shading does not change the measured coverage."],
      [".atlas-selection", "Choose an observation", "Choose a satellite observation date and an image grid when those controls are available. A date identifies a source pass; it is separate from when ForestProof checked the report."],
      [".atlas-measure", "Read usable coverage", "The ring is the share of sampled cell centres that had a usable surface classification for the selected pass. The denominator tells you how many centres were sampled."],
      [".atlas-counts", "Separate visible from unassessed", "Visible centres had a usable classification. Unassessed centres did not. They are not evidence that nothing happened, and they should not be silently treated as unchanged."],
      [".atlas-bottom-bar", "Keep map layers in their lane", "The research rectangle, satellite image and elevation context have different meanings. Optional 3D is historical elevation context, not a forest-canopy or forest-loss measurement."],
      [".atlas-primary", "Follow the exact observation", "This link opens the selected observation in the report while carrying its date and grid. If that exact record is unavailable, ForestProof should say so instead of substituting another date."],
    ],
    "/visibility": [
      [".grid-controls", "Choose one image grid", "The two grids overlap. Keep one grid selected while comparing dates so you compare the same sampled area."],
      [".pass-choices", "Choose a dated satellite pass", "Each timeline stop is one observation date. A bar shows the share of sampled centres with a usable classification on that date."],
      [".scene-panel", "Inspect the source image", "This is image context for the selected date and grid when a matching crop is available. If it is unavailable, the counts remain separate and are not replaced with another image."],
      [".observation-panel", "Read the coverage measurement", "The ring and bar show usable coverage within the sampled centres. Visible and unassessed are parts of the same sample; neither is a forest-loss result."],
      [".cell-breakdown", "Check the counts and date", "Visible, unassessed and sampled centres add context to the percentage. The observation date is the satellite pass date, not the time ForestProof checked its source."],
      [".change-limit", "Know what the evidence cannot say", "A usable optical view does not establish vegetation loss, cause, authorization or legality. A comparison needs suitable observations, a qualified method and human review."],
      [".continue-workflow", "Continue with the real observations", "The walkthrough explains how dated visibility is measured and what it cannot establish. It does not create a case or claim an event."],
    ],
    "/study/geta": [
      [".intro", "A fixed, dated study", "This comparison uses selected Sentinel-2 passes on 13, 18 and 20 December 2026 over a provisional research area. It is a fixed study, not a live alert feed."],
      [".select-line", "Choose a block", "A block is one part of the research rectangle. Selecting a block narrows the same dated measurements to that part of the area."],
      [".comparisons", "Choose what the dates mean", "Both dates counts places usable on both selected passes. Single date shows one pass. Last seen counts each place once on its latest usable date through the selected end date."],
      [".map", "Read the map and patterns", "Blue marks places usable on both chosen dates; stripes mark gaps. A gap means the comparison lacks a usable observation there. It does not mean the forest was unchanged."],
      [".reading", "Read the result in plain language", "Check the selected area, dates, count and denominator together. A low shared count means a limited comparison, not a confident finding about forest condition."],
      ["#question", "Ask about a particular day", "This control checks how the study's available observations relate to a date you enter. It does not retrieve a new image or confirm a ground event."],
      ["main > details:last-of-type", "Inspect the source and method", "Open this section for source, classification, sample and version details. The source check time and satellite observation dates answer different questions."],
    ],
    "/tour": [
      [".ot-release", "Check the data before the story", "This walkthrough uses the fixed public Sentinel-2 visibility study. The location is a provisional research rectangle, not an official forest boundary."],
      ["#what-is-an-observation", "A date is one satellite pass", "Each date identifies a separate source observation. Cloud, shadow and quality checks can make some sampled locations unassessed."],
      [".ot-comparison", "Compare the same places", "The counts show 2,932 locations usable on 18 December, 7,932 on 20 December, and 1,100 usable on both dates out of 27,722 sampled."],
      ["#coverage", "A coverage count has a narrow meaning", "These numbers describe whether the study could assess a sampled place. They do not count forest-loss events or establish what happened on the ground."],
      ["#limits", "Keep the human and evidence boundary clear", "This page creates no case or response. A real investigation needs more source-linked evidence and an accountable, authorized reviewer."],
      [".ot-next", "Open the published study", "Continue to the fixed report to choose a block, dates and comparison layer. The same observation limits apply there."],
    ],
    "/research": [
      [".fp-research-hero", "What this experiment tests", "This page describes a historical radar-rule comparison against mapped fire cells and matched controls. It tests one method in one setting; it is not a current Geta alert."],
      ["#threshold-title", "A threshold is a rule to examine", "The threshold controls how large a radar-return difference must be before the experimental rule flags a cell. Changing it changes the balance of misses and false alarms."],
      [".fp-rule-panel", "Read the comparison carefully", "The results compare mapped burn cells with matched controls. A flagged cell is not automatically a separate fire, forest incident or confirmed event."],
      ["#method", "Inspect the method and sample", "The method section describes how dates, cells and controls were selected. The study's denominator and regional limits matter when judging whether a rule is useful."],
    ],
    "/guide": [
      [".fp-hero", "The whole product in one view", "ForestProof is designed to connect sourced observations with human review and follow-up. Today the public Geta experience shows real visibility observations; the protected case workspace still uses clearly labelled synthetic records."],
      [".fp-guide-route", "Choose what to learn next", "Start with the real dated visibility report, follow its observation walkthrough, or inspect the historical research method. No public case is claimed here."],
      ["#coverage", "Start by asking how much could be seen", "A satellite can pass over an area while clouds, shadow or missing data leave the ground unassessed. Read the usable count and denominator before interpreting a picture."],
      ["#satellite-imagery", "Separate image from measurement", "A colour image provides visual context. The coverage classification and counts are separate measurements with their own source and limits."],
      [".fp-lineage", "Follow the human-owned steps", "Review, response and follow-up belong to people. Recording them makes the path retraceable; it does not prove cause or conservation impact."],
    ],
    "/discovery": [
      [".intro", "A small published collection", "Discovery searches ForestProof's curated public observations, places, research and guides. It is not a general web search and it does not search private cases."],
      ["[data-discovery-form]", "Search with everyday words", "Try a place such as Geta, a date or an image-grid code. The results come from the published collection only."],
      [".filters", "Narrow the results", "Type, place, date, source and coverage filters narrow this collection. A coverage filter describes visibility, not whether forest loss occurred."],
      ["[data-results]", "Open a source-grounded result", "Each result should keep its place, observation date, source and limitations visible. Open it to inspect the exact report record or its explanation."],
    ],
  };
  const hintPlans = {
    "/welcome": [
      [".planet-stage", "This Earth image is historical context. The locator identifies a provisional research rectangle, not a verified forest boundary."],
      [".coverage-reading", "This percentage is the share of sampled cell centres with a usable classification on this date. It does not measure forest loss."],
      [".case-summary", "This is a read-only walkthrough of real published observation measurements. It does not represent a confirmed Geta event or create a human review."],
      [".benchmark", "The radar comparison is historical research against mapped fire cells and controls. It is not an operational alert feed."],
    ],
    "/atlas/geta": [
      [".atlas-scope", "The rectangle is a research extent. It is not an official forest boundary or an authorized monitoring area."],
      [".atlas-measure", "Usable coverage counts sampled cell centres with a usable classification for the selected observation."],
      [".atlas-bottom-bar", "Elevation and image context help locate the place. They do not change the measured observation."],
      [".atlas-inspector-note", "Coverage describes what the source could assess. A forest-change conclusion needs additional evidence and human review."],
    ],
    "/visibility": [
      [".comparison-note", "An empty part of a bar means those sampled centres were unassessed on that pass."],
      [".coverage-caption", "This is an aggregate share of sampled centres, not a map of individual tree locations."],
      [".change-limit", "Visibility alone does not establish forest loss, its cause, authorization or legality."],
      [".scene-note", "The source image provides visual context. The coverage count remains a separate measurement."],
    ],
    "/study/geta": [
      [".limit", "The fixed study describes sampled optical visibility. It does not establish vegetation change or ground conditions."],
      ["#trade", "Both dates counts only locations usable on both selected passes. A small shared count means a limited comparison."],
      ["#summary", "The summary explains the selected block and pair. Dates, denominators and missing observations remain important."],
    ],
    "/tour": [
      [".ot-release-note", "This is a provisional research rectangle, not an official Geta Forest boundary or a live monitoring area."],
      [".ot-shared-card", "The shared count describes sample locations with a usable view on both dates. It is not an incident count."],
      [".ot-limit-grid", "No forest-loss event, cause, authorization or impact is established by this visibility study."],
    ],
    "/research": [
      [".fp-research-hero", "This is a bounded historical experiment. Its findings do not qualify a live Geta alert service."],
      [".fp-study-method", "The sample, matching, dates and denominator define what this experiment can support."],
    ],
    "/guide": [
      [".fp-tour-plate", "This is the intended evidence-and-response path. People retain responsibility for review and action."],
      ["#coverage", "A usable cell is not the same as a confirmed forest condition. Read how much was assessed and how much remains unknown."],
    ],
    "/discovery": [
      [".status", "A report-check time says when ForestProof checked its source. It is different from each satellite observation date."],
      [".result", "This result is part of the published public collection. It does not search private case records."],
    ],
  };

  for (const [selector, text] of hintPlans[route] || []) {
    const target = document.querySelector(selector);
    if (target && !target.dataset.fpHint) target.dataset.fpHint = text;
  }
  for (const [selector, stepTitle, stepCopy] of pageSteps[route] || []) {
    const target = document.querySelector(selector);
    if (target && visible(target) && !target.dataset.fpHint) {
      target.dataset.fpHint = `${stepTitle}. ${stepCopy}`;
      target.dataset.fpHintLabel = stepTitle;
    }
  }
  document.querySelectorAll(".fp-home-tour-button[hidden]").forEach(button => { button.hidden = false; });
  const chainKey = "forestproof-learning-path";
  const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

  let steps = [];
  let current = 0;
  let complete = false;
  let returnFocus = null;
  let highlighted = null;

  function visible(element) {
    if (!element || element.hidden || element.getAttribute("aria-hidden") === "true") return false;
    const style = window.getComputedStyle(element);
    return style.display !== "none" && style.visibility !== "hidden" && element.getClientRects().length > 0;
  }

  function closeHelp() {
    helpPanel.hidden = true;
    helpToggle.setAttribute("aria-expanded", "false");
  }

  function clearHighlight() {
    highlighted?.classList.remove("fp-tour-highlight");
    highlighted = null;
  }

  function moveCardFor(target) {
    if (window.innerWidth <= 700) {
      card.style.left = "1rem";
      card.style.right = "1rem";
      card.style.top = "auto";
      card.style.bottom = "max(1rem, env(safe-area-inset-bottom))";
      return;
    }
    const rect = target.getBoundingClientRect();
    const width = Math.min(352, window.innerWidth - 32);
    const onLeft = rect.left > window.innerWidth / 2;
    card.style.width = `${width}px`;
    card.style.left = onLeft ? "1rem" : "auto";
    card.style.right = onLeft ? "auto" : "1rem";
    const height = card.getBoundingClientRect().height;
    const top = Math.max(88, Math.min(rect.top, window.innerHeight - height - 16));
    card.style.top = `${top}px`;
    card.style.bottom = "auto";
  }

  function revealTarget(target) {
    clearHighlight();
    highlighted = target;
    target.classList.add("fp-tour-highlight");
    const behavior = reducedMotion ? "auto" : "smooth";
    target.scrollIntoView({ block: "center", inline: "nearest", behavior });
    requestAnimationFrame(() => {
      if (window.innerWidth <= 700 && card.offsetHeight) {
        const rect = target.getBoundingClientRect();
        const safeBottom = window.innerHeight - card.offsetHeight - 28;
        if (rect.bottom > safeBottom) {
          window.scrollBy({ top: rect.bottom - safeBottom, behavior });
        }
      }
      moveCardFor(target);
    });
  }

  function showStep(index) {
    clearHighlight();
    complete = false;
    current = index;
    const step = steps[current];
    if (!step) return finishTour();
    title.textContent = step.title;
    copy.textContent = step.copy;
    progress.textContent = `Step ${current + 1} of ${steps.length} · ${pageName()}`;
    backButton.hidden = current === 0;
    nextButton.textContent = current === steps.length - 1 ? "Finish this page" : "Next";
    skipButton.textContent = "Skip tour";
    revealTarget(step.target);
    nextButton.focus({ preventScroll: true });
  }

  function pageName() {
    return ({
      "/welcome": "Welcome",
      "/atlas/geta": "Geta Atlas",
      "/visibility": "Observations",
      "/tour": "Observation walkthrough",
      "/research": "Research",
      "/guide": "Guide",
      "/discovery": "Discovery",
      "/study/geta": "Dated study",
    })[route] || "ForestProof";
  }

  function startTour(opener) {
    closeHelp();
    returnFocus = opener && helpPanel.contains(opener)
      ? helpToggle
      : opener || document.activeElement || helpToggle;
    steps = (pageSteps[route] || []).map(([selector, stepTitle, stepCopy]) => ({
      target: document.querySelector(selector), title: stepTitle, copy: stepCopy,
    })).filter(step => visible(step.target));
    card.hidden = false;
    if (!steps.length) {
      clearHighlight();
      complete = true;
      progress.textContent = pageName();
      title.textContent = "This page is unavailable right now.";
      copy.textContent = "Use the full guide for the product explanation, then return when this page is available.";
      backButton.hidden = true;
      nextButton.hidden = true;
      skipButton.textContent = "Close";
      helpToggle.setAttribute("aria-expanded", "false");
      closeButton.focus({ preventScroll: true });
      return;
    }
    showStep(0);
  }

  function finishTour() {
    clearHighlight();
    complete = true;
    const next = nextPage;
    progress.textContent = "Page tour complete";
    title.textContent = "You’ve got the main idea.";
    copy.textContent = next
      ? `Next in the learning path: ${next.label}. You can stay here, skip ahead or close the tour.`
      : "You can reopen this tour from Help & tour, or use the full guide to revisit any topic.";
    backButton.hidden = true;
    nextButton.textContent = next ? `Continue · ${next.label}` : "Open the full guide";
    skipButton.textContent = "Close";
    nextButton.focus({ preventScroll: true });
  }

  function closeTour(restore = true) {
    clearHighlight();
    card.hidden = true;
    card.style.top = "";
    card.style.bottom = "";
    card.style.left = "";
    card.style.right = "";
    card.style.width = "";
    if (restore) (returnFocus?.isConnected ? returnFocus : helpToggle).focus({ preventScroll: true });
  }

  function continuePath() {
    if (complete && nextPage) {
      try { window.sessionStorage.setItem(chainKey, "continue"); } catch { /* optional convenience only */ }
      window.location.assign(nextPage.href);
      return;
    }
    closeTour();
    if (complete && !nextPage) window.location.assign("/guide");
  }

  helpToggle.addEventListener("click", () => {
    const open = helpToggle.getAttribute("aria-expanded") === "true";
    helpPanel.hidden = open;
    helpToggle.setAttribute("aria-expanded", String(!open));
    if (!open) helpPanel.querySelector("[data-fp-tour-start]")?.focus({ preventScroll: true });
  });
  for (const button of startButtons) button.addEventListener("click", () => startTour(button));
  backButton.addEventListener("click", () => showStep(Math.max(0, current - 1)));
  nextButton.addEventListener("click", () => {
    if (complete) return continuePath();
    if (current + 1 < steps.length) showStep(current + 1);
    else finishTour();
  });
  skipButton.addEventListener("click", () => closeTour());
  closeButton.addEventListener("click", () => closeTour());
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape") return;
    if (!card.hidden) closeTour();
    else if (!helpPanel.hidden) {
      closeHelp();
      helpToggle.focus({ preventScroll: true });
    }
    for (const button of document.querySelectorAll(".fp-inline-help[aria-expanded='true']")) {
      button.setAttribute("aria-expanded", "false");
    }
  });
  document.addEventListener("click", event => {
    if (!helpPanel.hidden && !event.target.closest(".fp-learning-dock")) closeHelp();
    const hint = event.target.closest(".fp-inline-help");
    for (const button of document.querySelectorAll(".fp-inline-help[aria-expanded='true']")) {
      if (button !== hint) button.setAttribute("aria-expanded", "false");
    }
  });

  document.querySelectorAll("[data-fp-hint]").forEach((target, index) => {
    if (target.querySelector(":scope > .fp-inline-help")) return;
    const text = target.dataset.fpHint.trim();
    if (!text) return;
    const button = document.createElement("button");
    const description = document.createElement("span");
    const id = `fp-hint-copy-${index + 1}`;
    button.type = "button";
    button.className = "fp-inline-help";
    const shortLabel = target.dataset.fpHintLabel || text.split(/[.!?](?:\s|$)/, 1)[0];
    button.setAttribute("aria-label", `Explain: ${shortLabel.slice(0, 70)}`);
    button.setAttribute("aria-expanded", "false");
    button.setAttribute("aria-describedby", id);
    button.innerHTML = '<span aria-hidden="true">?</span>';
    description.className = "fp-inline-help-copy";
    description.id = id;
    description.setAttribute("role", "tooltip");
    description.textContent = text;
    button.append(description);
    button.addEventListener("click", event => {
      event.stopPropagation();
      const open = button.getAttribute("aria-expanded") === "true";
      document.querySelectorAll(".fp-inline-help[aria-expanded='true']").forEach(other => other.setAttribute("aria-expanded", "false"));
      button.setAttribute("aria-expanded", String(!open));
    });
    if (target.matches("a, button, input, select, textarea, summary")) target.insertAdjacentElement("afterend", button);
    else target.append(button);
  });

  let shouldStart = false;
  try {
    shouldStart = window.sessionStorage.getItem(chainKey) === "continue";
    if (shouldStart) window.sessionStorage.removeItem(chainKey);
  } catch { /* tours remain available from the help button */ }
  if (shouldStart) startTour(helpToggle);
})();
