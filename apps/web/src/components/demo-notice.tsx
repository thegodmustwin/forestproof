import { demoMode } from "@/lib/demo";

export function DemoNotice() {
  return (
    <aside className="notice" role="note">
      <span aria-hidden="true">⚑</span>
      <span><b>{demoMode.label}.</b> {demoMode.description} <a href="https://vmi3711898.contaboserver.net/study/geta">Open the published real Geta observation study ↗</a></span>
    </aside>
  );
}
