"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ApiFailure, type Schema } from "@/lib/api/client";

const pageSize = 30;

function errorMessage(error: unknown) {
  if (error instanceof ApiFailure) return error.message;
  return error instanceof Error ? error.message : "The company catalog could not be loaded.";
}

export function CompanyDiscovery() {
  const [query, setQuery] = useState("");
  const [offset, setOffset] = useState(0);
  const [companies, setCompanies] = useState<Schema["Company"][]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      const params = new URLSearchParams({ offset: String(offset), limit: String(pageSize) });
      if (query.trim()) params.set("q", query.trim());
      void api<Schema["Company"][]>(`/companies?${params}`, { signal: controller.signal })
        .then((result) => { setCompanies(Array.isArray(result) ? result : []); setError(""); })
        .catch((reason: unknown) => { if (!(reason instanceof DOMException && reason.name === "AbortError")) setError(errorMessage(reason)); })
        .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    }, 220);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [offset, query, retry]);

  return <section aria-busy={loading}>
    <aside className="notice notice-synthetic" role="note"><strong>Backend company catalog.</strong> Company names and review counts come from active public synthetic records. Counts do not describe the full workforce.</aside>
    <form className="form-grid card section" role="search" onSubmit={(event) => { event.preventDefault(); setOffset(0); setLoading(true); }}>
      <div className="field field-full"><label htmlFor="company-search">Search companies</label><input id="company-search" type="search" value={query} onChange={(event) => { setQuery(event.target.value); setOffset(0); setLoading(true); setError(""); }} placeholder="Company name"/></div>
      <div className="field"><span className="screen-reader-only">Reset company search</span><button className="button button-small" type="button" onClick={() => { setQuery(""); setOffset(0); setLoading(true); setError(""); }}>Clear search</button></div>
    </form>
    {loading && <p className="section" role="status">Loading companies from the API…</p>}
    {error && <div className="error-card section" role="alert"><strong>Company search failed.</strong><p>{error}</p><button className="button button-small" onClick={() => { setLoading(true); setRetry((value) => value + 1); }}>Try again</button></div>}
    {!loading && !error && companies.length === 0 && <div className="section"><h2>{offset ? "No more companies on this page" : "No companies match this search"}</h2><p>{offset ? "Return to the previous page or change your search." : "Try another company name."}</p></div>}
    {!error && companies.length > 0 && <div className="grid section">{companies.map((company) => <article className="card role-card" key={company.id}>
      <div className="role-meta"><span className={`badge ${company.synthetic ? "badge-synthetic" : "badge-muted"}`}>{company.synthetic ? "Synthetic company" : "Company record"}</span><span className="badge badge-muted">{company.review_count} eligible reviews</span></div>
      <h2><Link href={`/companies/${encodeURIComponent(company.id)}`}>{company.name}</Link></h2>
      <p>{company.domain || "No domain returned"}</p>
      <Link className="button button-small" href={`/companies/${encodeURIComponent(company.id)}`}>Review evidence</Link>
    </article>)}</div>}
    {!error && (companies.length > 0 || offset > 0) && <nav className="button-row section" aria-label="Company result pages"><button className="button" disabled={offset === 0 || loading} onClick={() => { setOffset((value) => Math.max(0, value - pageSize)); setLoading(true); }}>Previous {pageSize}</button><span className="help-text">Page {Math.floor(offset / pageSize) + 1}</span><button className="button" disabled={loading || companies.length < pageSize} onClick={() => { setOffset((value) => value + pageSize); setLoading(true); }}>Next {pageSize}</button></nav>}
  </section>;
}
