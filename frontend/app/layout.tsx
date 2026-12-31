import type { Metadata } from "next";
import { AppShell } from "./app-shell";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "CareerLens AI — Make career decisions with clearer evidence", template: "%s · CareerLens AI" },
  description: "Explore explainable role relevance, skill evidence and fictional company insights. Independent student decision support.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en" data-theme="light" data-scroll-behavior="smooth"><body><a className="skip-link" href="#main">Skip to content</a><div className="site-frame"><AppShell>{children}</AppShell></div></body></html>;
}
