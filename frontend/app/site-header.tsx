"use client";

import Link from "next/link";
import { useRef, useState } from "react";

const links = [["Explore", "/occupations"], ["Roles", "/roles"], ["Companies", "/companies"], ["Methodology", "/methodology"]] as const;
export function SiteHeader({ theme, onToggleTheme }: { theme: "light" | "dark"; onToggleTheme: () => void }) {
  const [open, setOpen] = useState(false);
  const firstLink = useRef<HTMLAnchorElement>(null);
  const toggle = useRef<HTMLButtonElement>(null);
  const setMenu = (next: boolean) => { setOpen(next); if (next) requestAnimationFrame(() => firstLink.current?.focus()); else toggle.current?.focus(); };
  return <header className="site-header">
    <Link className="brand" href="/" aria-label="CareerLens home"><span className="brand-mark" aria-hidden="true">C</span><span>CareerLens<span className="brand-ai"> AI</span></span></Link>
    <nav id="main-navigation" className={open ? "main-nav nav-open" : "main-nav"} aria-label="Main navigation">
      {links.map(([label, href], index) => <Link key={href} ref={index === 0 ? firstLink : undefined} href={href} onClick={() => setOpen(false)}>{label}</Link>)}
      <Link href="/dashboard" onClick={() => setOpen(false)}>Workspace</Link>
    </nav>
     <div className="header-actions"><button className="theme-toggle" type="button" onClick={onToggleTheme} aria-label={`Switch to ${theme === "light" ? "dark" : "light"} theme`} title={`Switch to ${theme === "light" ? "dark" : "light"} theme`}><span aria-hidden="true">{theme === "light" ? "◐" : "☼"}</span><span className="theme-toggle-label">{theme === "light" ? "Dark" : "Light"}</span></button><Link className="button button-small button-primary" href="/sign-in">Sign in</Link><button ref={toggle} className="menu-toggle" type="button" aria-expanded={open} aria-controls="main-navigation" onKeyDown={(event) => { if (event.key === "Escape") setMenu(false); }} onClick={() => setMenu(!open)} aria-label={open ? "Close navigation" : "Open navigation"}><span/><span/><span/></button></div>
  </header>;
}

export function SiteFooter() {
  return <footer className="site-footer"><div><Link className="brand footer-brand" href="/">CareerLens<span className="brand-ai"> AI</span></Link><p>Independent student decision support.</p></div><div className="footer-links"><Link href="/occupations">US occupations</Link><Link href="/privacy">Privacy</Link><Link href="/methodology">Methodology</Link><Link href="/settings">Settings</Link></div><p className="footer-note">Synthetic examples are clearly labeled. Relevance is not a hiring prediction.</p></footer>;
}
