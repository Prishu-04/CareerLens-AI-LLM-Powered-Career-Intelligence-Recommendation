"use client";

import { useEffect, useState } from "react";

type Occupation = {
  title: string;
  description: string;
  skills: [string, number][];
  matches: string[];
};
type Catalog = Record<string, Occupation>;

export default function Occupations() {
  const [roles, setRoles] = useState<Catalog>({});
  const [status, setStatus] = useState("Loading occupational data…");
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const response = await fetch("/occupations-data/catalog.json", {
          signal: AbortSignal.any([controller.signal, AbortSignal.timeout(10000)]),
          cache: "no-store",
        });
        if (!response.ok) throw new Error();
        const catalog: Catalog = await response.json();
        const ids = Object.keys(catalog);
        if (!ids.length) throw new Error();
        setRoles(catalog);
        setSelected(ids[0]);
        setStatus(`${ids.length} rated occupations. Search by title or occupation code.`);
      } catch {
        if (!controller.signal.aborted) setStatus("The real dataset is unavailable. For local use, run make occupations and restart the web service.");
      }
    }
    void load();
    return () => controller.abort();
  }, []);
  const ids = Object.keys(roles).filter(id => `${id} ${roles[id].title}`.toLowerCase().includes(query.trim().toLowerCase()));
  const current = ids.includes(selected) ? selected : ids[0];
  const role = roles[current];
  return <main className="page-wrap" id="main">
    <p className="eyebrow">Real US occupational data</p>
    <h1>Explore occupations</h1>
    <p>Compare everyday work and the importance of different skills. These national ratings describe occupations, not vacancies or individual candidates.</p>
    <p role="status">{status}</p>
    {selected && <>
      <div className="grid grid-two section">
        <div className="field"><label htmlFor="occupation-search">Find an occupation</label>
          <input id="occupation-search" type="search" value={query} onChange={e => setQuery(e.target.value)} placeholder="For example, software"/></div>
        <div className="field"><label htmlFor="occupation-select">Matching titles ({ids.length})</label>
          <select id="occupation-select" disabled={!ids.length} value={current ?? ""} onChange={e => setSelected(e.target.value)}>
            {ids.map(id => <option key={id} value={id}>{roles[id].title}</option>)}
          </select></div>
      </div>
      {role ? <div className="grid grid-two section" aria-live="polite">
        <article className="card"><p className="eyebrow">{current}</p><h2>{role.title}</h2><p>{role.description}</p>
          <h3>Top skills by importance</h3>
          <ul>{role.skills.map(([name, score]) => <li key={name}>{name} · {score.toFixed(2)} / 5</li>)}</ul>
        </article>
        <article className="card"><h2>Similar occupations</h2>
          <p>CareerLens ranks the other occupations using description text and occupational ratings. Select one to inspect its evidence.</p>
          <ol>{role.matches.map(id => <li key={id}><button type="button" className="button button-small" onClick={() => {setQuery(""); setSelected(id);}}>{roles[id].title}</button></li>)}</ol>
        </article>
      </div> : <p>No results. Try a shorter title or clear your search.</p>}
    </>}
    <p className="section">Adapted from the <a href="https://www.onetcenter.org/database.html">O*NET® 31.1 Database</a> by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. CareerLens selected ratings and computed rankings. USDOL/ETA has not approved, endorsed or tested these changes. O*NET® is a trademark of USDOL/ETA.</p>
  </main>;
}
