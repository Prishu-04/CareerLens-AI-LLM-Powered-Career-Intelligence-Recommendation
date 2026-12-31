"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiFailure, type Schema } from "@/lib/api/client";

const pageSize = 30;
type Role = Schema["RoleCard"];

function errorMessage(error: unknown) {
  if (error instanceof ApiFailure) return error.message;
  return error instanceof Error ? error.message : "The role catalog could not be loaded.";
}

export function RoleDiscovery() {
  const [query, setQuery] = useState("");
  const [family, setFamily] = useState("");
  const [skill, setSkill] = useState("");
  const [location, setLocation] = useState("");
  const [workMode, setWorkMode] = useState("");
  const [experience, setExperience] = useState("");
  const [offset, setOffset] = useState(0);
  const [roles, setRoles] = useState<Role[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      const params = new URLSearchParams({ offset: String(offset), limit: String(pageSize) });
      if (query.trim()) params.set("q", query.trim());
      if (family.trim()) params.set("family", family.trim());
      if (skill.trim()) params.set("skill", skill.trim());
      if (location.trim()) params.set("location", location.trim());
      if (workMode) params.set("work_mode", workMode);
      if (experience) params.set("experience", experience);
      void api<Role[]>(`/roles?${params}`, { signal: controller.signal })
        .then((result) => { setRoles(Array.isArray(result) ? result : []); setError(""); })
        .catch((reason: unknown) => { if (!(reason instanceof DOMException && reason.name === "AbortError")) setError(errorMessage(reason)); })
        .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    }, 220);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [experience, family, location, offset, query, retry, skill, workMode]);

  const update = (setter: (value: string) => void, value: string) => {
    setter(value);
    setOffset(0);
    setLoading(true);
    setError("");
  };

  return <section aria-busy={loading}>
    <aside className="notice notice-synthetic" role="note"><strong>Backend role catalog.</strong> Role details and the filters below come from the CareerLens API. Records may be synthetic; each card identifies its source.</aside>
    <form className="form-grid card section" role="search" onSubmit={(event) => { event.preventDefault(); setOffset(0); setLoading(true); }}>
      <div className="field field-full"><label htmlFor="role-search">Search roles</label><input id="role-search" type="search" value={query} onChange={(event) => update(setQuery, event.target.value)} placeholder="Role title, description, or company"/></div>
      <div className="field"><label htmlFor="role-family">Role family</label><input id="role-family" value={family} onChange={(event) => update(setFamily, event.target.value)} placeholder="Filter by family"/></div>
      <div className="field"><label htmlFor="role-skill">Skill</label><input id="role-skill" value={skill} onChange={(event) => update(setSkill, event.target.value)} placeholder="Filter by listed skill"/></div>
      <div className="field"><label htmlFor="role-location">Location</label><input id="role-location" value={location} onChange={(event) => update(setLocation, event.target.value)} placeholder="Filter by location"/></div>
      <div className="field"><label htmlFor="role-work-mode">Work mode</label><select id="role-work-mode" value={workMode} onChange={(event) => update(setWorkMode, event.target.value)}><option value="">Any work mode</option><option value="remote">Remote</option><option value="hybrid">Hybrid</option><option value="onsite">Onsite</option></select></div>
      <div className="field"><label htmlFor="role-experience">Experience</label><select id="role-experience" value={experience} onChange={(event) => update(setExperience, event.target.value)}><option value="">Any experience</option><option value="intern">Intern</option><option value="entry">Entry</option><option value="mid">Mid</option><option value="senior">Senior</option></select></div>
      <div className="field"><span className="screen-reader-only">Reset role filters</span><button className="button button-small" type="button" onClick={() => { setQuery(""); setFamily(""); setSkill(""); setLocation(""); setWorkMode(""); setExperience(""); setOffset(0); setLoading(true); }}>Clear filters</button></div>
    </form>
    {loading && <p className="section" role="status">Loading roles from the API…</p>}
    {error && <div className="error-card section" role="alert"><strong>Role search failed.</strong><p>{error}</p><button className="button button-small" onClick={() => { setLoading(true); setRetry((value) => value + 1); }}>Try again</button></div>}
    {!loading && !error && roles.length === 0 && <div className="section"><h2>{offset ? "No more roles on this page" : "No roles match these filters"}</h2><p>{offset ? "Return to the previous page or adjust your filters." : "Adjust or clear a filter to search the backend role catalog."}</p>{offset === 0 && <button className="button button-small" onClick={() => { setQuery(""); setFamily(""); setSkill(""); setLocation(""); setWorkMode(""); setExperience(""); setOffset(0); setLoading(true); }}>Clear filters</button>}</div>}
    {!error && roles.length > 0 && <><p className="help-text section">Showing {offset + 1}–{offset + roles.length}. The API does not return a total count for this list.</p><div className="grid">{roles.map((role) => <article className="card role-card" key={role.role_id}>
      <div className="role-meta"><span className={`badge ${role.synthetic ? "badge-synthetic" : "badge-muted"}`}>{role.synthetic ? "Synthetic role" : "Role record"}</span><span className="badge badge-muted">{role.family}</span></div>
      <h2><Link href={`/roles/${encodeURIComponent(role.role_id)}`}>{role.title}</Link></h2>
      <p>{role.description}</p>
      <div className="skill-list">{role.skills.slice(0, 5).map((item) => <span className="skill-chip" key={item.id}>{item.name} · {item.required ? "required" : "preferred/listed"}</span>)}</div>
      <p className="tiny muted">Source {role.source_id} · {role.source_version}</p>
    </article>)}</div></>}
    {!error && (roles.length > 0 || offset > 0) && <nav className="button-row section" aria-label="Role result pages"><button className="button" disabled={offset === 0 || loading} onClick={() => { setOffset((value) => Math.max(0, value - pageSize)); setLoading(true); }}>Previous {pageSize}</button><span className="help-text">Page {Math.floor(offset / pageSize) + 1}</span><button className="button" disabled={loading || roles.length < pageSize} onClick={() => { setOffset((value) => value + pageSize); setLoading(true); }}>Next {pageSize}</button></nav>}
  </section>;
}
