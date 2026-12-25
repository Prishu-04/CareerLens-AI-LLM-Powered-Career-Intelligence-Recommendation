"use client";

import Link from "next/link";
import { useState } from "react";

const links = [["Explore", "/demo"], ["Roles", "/roles"], ["Companies", "/companies"], ["Methodology", "/methodology"]] as const;
export function SiteHeader() {
  const [open, setOpen] = useState(false);
  return <header className="site-header">
    <Link className="brand" href="/" aria-label="CareerLens home"><span className="brand-mark" aria-hidden="true">C</span><span>CareerLens<span className="brand-ai"> AI</span></span></Link>
    <nav className={open ? "main-nav nav-open" : "main-nav"} aria-label="Main navigation">
      {links.map(([label, href]) => <Link key={href} href={href} onClick={() => setOpen(false)}>{label}</Link>)}
      <Link href="/dashboard" onClick={() => setOpen(false)}>Workspace</Link>
    </nav>
    <div className="header-actions"><Link className="button button-small button-primary" href="/sign-in">Sign in</Link><button className="menu-toggle" type="button" aria-expanded={open} aria-controls="main-navigation" onClick={() => setOpen(!open)} aria-label={open ? "Close navigation" : "Open navigation"}><span/><span/><span/></button></div>
  </header>;
}

export function SiteFooter() {
  return <footer className="site-footer"><div><Link className="brand footer-brand" href="/">CareerLens<span className="brand-ai"> AI</span></Link><p>Independent student decision support.</p></div><div className="footer-links"><Link href="/privacy">Privacy</Link><Link href="/methodology">Methodology</Link><Link href="/settings">Settings</Link></div><p className="footer-note">Synthetic examples are clearly labeled. Relevance is not a hiring prediction.</p></footer>;
}
