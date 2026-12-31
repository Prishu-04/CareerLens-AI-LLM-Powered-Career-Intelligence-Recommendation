"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { SiteFooter, SiteHeader } from "./site-header";

const workspaceLinks = [
  ["Dashboard", "/dashboard"],
  ["Profile and evidence", "/profile"],
  ["Role discovery", "/roles"],
  ["Recommendations", "/recommendations"],
  ["Skill comparison", "/skill-gap"],
  ["Companies", "/companies"],
  ["Company comparison", "/compare"],
  ["Application writing", "/entry-sheet"],
  ["Career copilot", "/copilot"],
  ["Saved roles", "/saved"],
  ["Settings", "/settings"],
] as const;

const publicRoutes = new Set(["/", "/sign-in", "/methodology", "/privacy", "/demo"]);

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const showSidebar = !publicRoutes.has(pathname);

  useEffect(() => {
    const stored = window.localStorage.getItem("careerlens-theme");
    const nextTheme = stored === "dark" ? "dark" : "light";
    document.documentElement.dataset.theme = nextTheme;
    const frame = window.requestAnimationFrame(() => setTheme(nextTheme));
    return () => window.cancelAnimationFrame(frame);
  }, []);

  const toggleTheme = () => {
    const nextTheme = theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = nextTheme;
    window.localStorage.setItem("careerlens-theme", nextTheme);
    setTheme(nextTheme);
  };

  return <>
    <SiteHeader theme={theme} onToggleTheme={toggleTheme}/>
    <div className={`application-layout${showSidebar ? " has-sidebar" : ""}${sidebarCollapsed ? " sidebar-collapsed" : ""}`}>
      {showSidebar && <aside className="workspace-sidebar" aria-label="Workspace navigation">
        <div className="sidebar-heading">
          <span className="sidebar-label">Workspace</span>
          <button className="sidebar-collapse" type="button" aria-label={sidebarCollapsed ? "Expand workspace navigation" : "Collapse workspace navigation"} aria-expanded={!sidebarCollapsed} onClick={() => setSidebarCollapsed(!sidebarCollapsed)}>
            <span aria-hidden="true">{sidebarCollapsed ? "→" : "←"}</span>
          </button>
        </div>
        <nav aria-label="Workspace pages">
          {workspaceLinks.map(([label, href]) => <Link key={href} href={href} aria-current={pathname === href || pathname.startsWith(`${href}/`) ? "page" : undefined} title={sidebarCollapsed ? label : undefined}>
            <span className="sidebar-link-mark" aria-hidden="true">{label.slice(0, 1)}</span>
            <span className="sidebar-link-label">{label}</span>
          </Link>)}
          {pathname.startsWith("/admin") && <>
            <Link href="/admin" aria-current={pathname === "/admin" ? "page" : undefined} title={sidebarCollapsed ? "Admin overview" : undefined}><span className="sidebar-link-mark" aria-hidden="true">A</span><span className="sidebar-link-label">Admin overview</span></Link>
            <Link href="/admin/corpus" aria-current={pathname === "/admin/corpus" ? "page" : undefined} title={sidebarCollapsed ? "Corpus workspace" : undefined}><span className="sidebar-link-mark" aria-hidden="true">C</span><span className="sidebar-link-label">Corpus workspace</span></Link>
            <Link href="/admin/jobs" aria-current={pathname === "/admin/jobs" ? "page" : undefined} title={sidebarCollapsed ? "Job monitor" : undefined}><span className="sidebar-link-mark" aria-hidden="true">J</span><span className="sidebar-link-label">Job monitor</span></Link>
          </>}
        </nav>
      </aside>}
      <div className="application-content">{children}</div>
    </div>
    <SiteFooter/>
  </>;
}
