import type { Metadata } from "next";
import "./globals.css";
import "maplibre-gl/dist/maplibre-gl.css";
import { AppShell } from "@/components/app-shell";

export const metadata: Metadata = {
  title: "ForestProof | Observation review demo",
  description: "A clearly labelled demo workspace for learning how environmental observations, human review and follow-up can be connected.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
