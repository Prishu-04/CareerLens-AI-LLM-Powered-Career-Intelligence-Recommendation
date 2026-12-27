"use client";

import Papa from "papaparse";
import { useEffect, useMemo, useState } from "react";

type Occupation = {
  title: string;
  description: string;
  skills: [string, number][];
  matches: string[];
};
type Catalog = Record<string, Occupation>;
type Rating = {
  soc: string;
  element_id: string;
  domain: string;
  element: string;
  importance: string;
  date: string;
  source: string;
  split: string;
};
const pageSize = 50;

export default function Occupations() {
  const [roles, setRoles] = useState<Catalog>({});
  const [status, setStatus] = useState("Loading occupational data…");
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState("");
  const [ratings, setRatings] = useState<Rating[]>([]);
  const [ratingsStatus, setRatingsStatus] = useState("Loading source ratings…");
  const [ratingsQuery, setRatingsQuery] = useState("");
  const [domain, setDomain] = useState("all");
  const [page, setPage] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const options = { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(20000)]), cache: "no-store" as RequestCache };
        const [catalogResponse, ratingsResponse] = await Promise.all([
          fetch("/occupations-data/catalog.json", options),
          fetch("/occupations-data/ratings.csv", options),
        ]);
        if (!catalogResponse.ok || !ratingsResponse.ok) throw new Error();
        const catalog: Catalog = await catalogResponse.json();
        const ids = Object.keys(catalog);
        if (!ids.length) throw new Error();
        const parsed = Papa.parse<Rating>(await ratingsResponse.text(), { header: true, skipEmptyLines: true });
        if (parsed.errors.length || parsed.data.length <= 100000) throw new Error();
        setRoles(catalog);
        setSelected(ids[0]);
        setStatus(`${ids.length} rated occupations. Search by title or occupation code.`);
        setRatings(parsed.data);
        setRatingsStatus(`${parsed.data.length.toLocaleString()} source-derived O*NET® importance ratings loaded.`);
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
  const filteredRatings = useMemo(() => {
    const q = ratingsQuery.trim().toLowerCase();
    return ratings.filter((row) => (domain === "all" || row.domain === domain)
      && (!q || `${row.soc} ${roles[row.soc]?.title ?? ""} ${row.element_id} ${row.element} ${row.domain}`.toLowerCase().includes(q)));
  }, [ratings, ratingsQuery, domain, roles]);
  const pageCount = Math.max(1, Math.ceil(filteredRatings.length / pageSize));
  const visibleRatings = filteredRatings.slice(page * pageSize, (page + 1) * pageSize);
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
    <section className="section" aria-labelledby="source-ratings-title">
      <div className="section-heading"><div><p className="eyebrow">Original O*NET® records</p><h2 id="source-ratings-title">Browse all importance ratings</h2></div><a className="button button-small" href="/occupations-data/ratings.csv" download>Download full CSV</a></div>
      <p>These are the 100,917 nonsuppressed importance ratings from O*NET® 31.1 across abilities, essential skills, transferable skills, and knowledge. They are real occupational survey and analyst estimates, not generated examples, job postings, or individual skill claims. The evaluation partition is added by CareerLens.</p>
      <p role="status">{ratingsStatus}</p>
      {ratings.length > 0 && <>
        <div className="form-grid section">
          <div className="field"><label htmlFor="ratings-search">Search records</label><input id="ratings-search" type="search" value={ratingsQuery} onChange={(event) => {setRatingsQuery(event.target.value); setPage(0);}} placeholder="Occupation, code, skill or element"/></div>
          <div className="field"><label htmlFor="ratings-domain">Rating category</label><select id="ratings-domain" value={domain} onChange={(event) => {setDomain(event.target.value); setPage(0);}}><option value="all">All categories</option><option value="abilities">Abilities</option><option value="essential_skills">Essential skills</option><option value="transferable_skills">Transferable skills</option><option value="knowledge">Knowledge</option></select></div>
        </div>
        <p className="help-text section">Showing {filteredRatings.length ? page * pageSize + 1 : 0}–{Math.min((page + 1) * pageSize, filteredRatings.length)} of {filteredRatings.length.toLocaleString()} matching records · Page {page + 1} of {pageCount}</p>
        <div className="table-wrap"><table className="data-table"><thead><tr><th>Occupation</th><th>Code</th><th>Category</th><th>Element</th><th>Importance</th><th>Rating date</th><th>Source</th><th>Evaluation partition</th></tr></thead><tbody>{visibleRatings.map((row) => <tr key={`${row.soc}:${row.element_id}`}><td>{roles[row.soc]?.title ?? "Occupation"}</td><td><code>{row.soc}</code></td><td>{row.domain.replaceAll("_", " ")}</td><td>{row.element}</td><td>{Number(row.importance).toFixed(2)} / 5</td><td>{row.date}</td><td>{row.source}</td><td>{row.split}</td></tr>)}</tbody></table></div>
        <div className="button-row section"><button className="button" disabled={page === 0} onClick={() => setPage((value) => value - 1)}>Previous 50</button><button className="button" disabled={page + 1 >= pageCount} onClick={() => setPage((value) => value + 1)}>Next 50</button></div>
      </>}
    </section>
    <p className="section">Adapted from the <a href="https://www.onetcenter.org/database.html">O*NET® 31.1 Database</a> by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. CareerLens selected ratings and computed rankings. USDOL/ETA has not approved, endorsed or tested these changes. O*NET® is a trademark of USDOL/ETA.</p>
  </main>;
}
