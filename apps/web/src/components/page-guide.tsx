"use client";

import { useEffect, useRef, useState } from "react";

type GuideStep = { title: string; copy: string };
type PageGuideContent = { title: string; intro: string; steps: GuideStep[]; reality: string };

const commonReality = "This protected workspace is a product demo. Its case records, owners, actions and outcomes are synthetic. They are not reports about real people or real events.";

function guideFor(pathname: string): PageGuideContent {
  if (pathname.startsWith("/cases/")) return {
    title: "Case workspace",
    intro: "A case page is meant to keep one observation, its review and its follow-up connected.",
    steps: [
      { title: "Start with the source", copy: "Read the observation identity and its evidence before looking at a case status. A satellite observation is a reason to investigate, not a conclusion." },
      { title: "Read the recorded review", copy: "The timeline shows who owns the demo record and which review steps were saved. A status describes workflow progress; it does not prove the event or its cause." },
      { title: "Use actions as a workflow lesson", copy: "Buttons on this page change a synthetic demo record only. They do not contact an agency, assign a real person or create a real-world follow-up." },
    ],
    reality: commonReality,
  };
  if (pathname.startsWith("/monitor/")) return {
    title: "Landscape explorer",
    intro: "Use the map to orient yourself and open an observation for closer review.",
    steps: [
      { title: "Orient on the map", copy: "The map is geographic context. A drawn research area is not an official forest boundary or a legal monitoring area." },
      { title: "Choose an observation", copy: "The controls select a record and its source context. The protected app’s records are synthetic; the date and map alone do not establish a ground event." },
      { title: "Continue only when the evidence supports it", copy: "Open a record to learn how review could be organized. For real dated Sentinel-2 visibility over Geta, open the public observation report." },
    ],
    reality: commonReality,
  };
  if (pathname === "/operations") return {
    title: "Investigation desk",
    intro: "This page organizes saved review records so a human can see which one needs attention.",
    steps: [
      { title: "Read the queue summary", copy: "Open, closed and saved counts describe records in this demo store. They are not counts of current environmental incidents." },
      { title: "Filter the list", copy: "Use the Show control to view all records, open records or closed records. An empty list means no matching demo record is saved here." },
      { title: "Open a record", copy: "Choose Review to inspect its observation, owner, history and next step. The case data is synthetic and no action is sent outside this demo." },
    ],
    reality: commonReality,
  };
  if (pathname === "/outcomes") return {
    title: "Outcome graph",
    intro: "The graph is designed to show how an observation, a review and later evidence relate.",
    steps: [
      { title: "Follow the connections", copy: "A line means the demo record has a stored relationship between two workflow items. It is not proof of causality." },
      { title: "Inspect what is present", copy: "Source evidence, actions and follow-up should be read as separate records with their own dates and limits." },
      { title: "Notice what is not measured", copy: "A completed case is not the same as a successful environmental outcome. This demo has no verified conservation-impact measurement." },
    ],
    reality: commonReality,
  };
  if (pathname === "/legal") return {
    title: "Legal context",
    intro: "This page explains what a legal document would need before a reviewer could assess whether it applies.",
    steps: [
      { title: "Look for a source document", copy: "Authority, issuing body and an identifiable source must be available. A blank library does not prove that no document exists elsewhere." },
      { title: "Check time and place", copy: "An authentic document still needs dates, geographic scope, current status and relevant amendments checked." },
      { title: "Leave legal judgment to qualified people", copy: "ForestProof must not infer illegality from a satellite signal or from a missing permit record." },
    ],
    reality: "No verified operative order, permit corpus or legal conclusion is loaded in this demo. The empty library is not a finding about the real world.",
  };
  if (pathname === "/sources") return {
    title: "Data sources",
    intro: "Use this page to tell which providers are actually connected and what each source can support.",
    steps: [
      { title: "Read the status as an implementation state", copy: "Public report, research, candidate and unqualified describe different levels of readiness. A listed provider is not automatically connected." },
      { title: "Keep source and measurement separate", copy: "A source image, a derived visibility count and a possible disturbance alert are different products with different limitations." },
      { title: "Open the real public observation", copy: "The separate Geta report contains dated Sentinel-2 visibility measurements. It is a fixed historical study, not a live forest-loss feed." },
    ],
    reality: commonReality,
  };
  return {
    title: "Command center",
    intro: "This page is a starting point for navigating the ForestProof demo workspace.",
    steps: [
      { title: "Read the top summary", copy: "Demo observations and saved review counts describe synthetic records in this workspace. The page does not show a verified live alert feed." },
      { title: "Choose where to go next", copy: "Open Landscape explorer to inspect a demo observation, or Investigation desk to learn how a saved review is organized." },
      { title: "See what real data is available", copy: "The public Geta report shows actual dated Sentinel-2 visibility measurements. It does not claim that forest loss or an incident occurred." },
    ],
    reality: commonReality,
  };
}

export function PageGuide({ pathname }: { pathname: string }) {
  const [open, setOpen] = useState(false);
  const [stepIndex, setStepIndex] = useState(0);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const guide = guideFor(pathname);
  const step = guide.steps[stepIndex];

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  function closeGuide() {
    dialogRef.current?.close();
    setOpen(false);
  }

  return <>
    <button className="page-guide-trigger" type="button" aria-haspopup="dialog" aria-expanded={open} onClick={() => { setStepIndex(0); setOpen(true); }}>
      <span aria-hidden="true">?</span> Page guide
    </button>
    <dialog ref={dialogRef} className="page-guide-dialog" aria-labelledby="page-guide-title" onClose={() => setOpen(false)}>
      <div className="page-guide-head"><div><p className="page-guide-kicker">A quick tour of this page</p><h2 id="page-guide-title">{guide.title}</h2></div><button type="button" className="page-guide-close" aria-label="Close page guide" onClick={closeGuide}>×</button></div>
      <p className="page-guide-intro">{guide.intro}</p>
      <div className="page-guide-progress" aria-live="polite">Step {stepIndex + 1} of {guide.steps.length}</div>
      <section className="page-guide-step" aria-live="polite" aria-atomic="true">
        <h3>{step.title}</h3><p>{step.copy}</p>
      </section>
      <aside className="page-guide-reality"><strong>What is real here?</strong><p>{guide.reality}</p></aside>
      <div className="page-guide-actions">
        <button className="page-guide-secondary" type="button" onClick={closeGuide}>Skip guide</button>
        <div><button className="page-guide-secondary" type="button" onClick={() => setStepIndex((value) => Math.max(0, value - 1))} disabled={stepIndex === 0}>Back</button><button className="page-guide-next" type="button" onClick={() => stepIndex === guide.steps.length - 1 ? closeGuide() : setStepIndex((value) => Math.min(guide.steps.length - 1, value + 1))}>{stepIndex === guide.steps.length - 1 ? "Finish" : "Next"}</button></div>
      </div>
    </dialog>
  </>;
}
