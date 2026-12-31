"use client";

import { useMemo, useState } from "react";

export type DirectoryRole = { id: number; title: string; level: string };
export type DirectoryCompany = {
  id: number;
  name: string;
  country: string;
  sector: string;
  careers_url: string;
  system_design_interviews: boolean;
  roles: { role_id: number; listed_for_company: boolean }[];
  listed_role_count: number;
};
export type TechDirectory = {
  source: { edition: string; disclaimer: string };
  sectors: { name: string; note: string }[];
  roles: DirectoryRole[];
  companies: DirectoryCompany[];
};

const pageSize = 30;

export function DirectoryCompaniesView({ directory }: { directory: TechDirectory }) {
  const [query, setQuery] = useState("");
  const [sector, setSector] = useState("");
  const [page, setPage] = useState(0);
  const companies = useMemo(() => {
    const search = query.trim().toLocaleLowerCase();
    return directory.companies.filter((company) => (!sector || company.sector === sector)
      && (!search || `${company.name} ${company.country} ${company.sector}`.toLocaleLowerCase().includes(search)));
  }, [directory.companies, query, sector]);
  const pageCount = Math.max(1, Math.ceil(companies.length / pageSize));
  const visible = companies.slice(page * pageSize, (page + 1) * pageSize);

  return <>
    <aside className="notice notice-warning" role="note"><span className="notice-dot" aria-hidden="true"/><div><strong>Company directory source.</strong> {directory.companies.length} companies across {directory.sectors.length} sectors from the provided {directory.source.edition} directory. Careers links and role types come from that file; they do not indicate live openings.</div></aside>
    <form className="form-grid card section" role="search" onSubmit={(event) => { event.preventDefault(); setPage(0); }}>
      <div className="field"><label htmlFor="company-search">Search companies</label><input id="company-search" type="search" value={query} onChange={(event) => { setQuery(event.target.value); setPage(0); }} placeholder="Company, country, or sector"/></div>
      <div className="field"><label htmlFor="company-sector">Sector</label><select id="company-sector" value={sector} onChange={(event) => { setSector(event.target.value); setPage(0); }}><option value="">All sectors</option>{directory.sectors.map((item) => <option key={item.name} value={item.name}>{item.name}</option>)}</select></div>
      <p className="help-text field-full">Showing {companies.length ? page * pageSize + 1 : 0}–{Math.min((page + 1) * pageSize, companies.length)} of {companies.length} companies.</p>
    </form>
    {visible.length ? <div className="grid section">{visible.map((company) => <article className="card role-card" key={company.id}>
      <div className="role-meta"><span className="badge badge-muted">{company.sector}</span>{company.system_design_interviews && <span className="badge badge-muted">System design interviews</span>}</div>
      <h2>{company.name}</h2><p>{company.country} · {company.listed_role_count} role types listed for this company</p>
      <a className="button button-small" href={company.careers_url} target="_blank" rel="noreferrer">{company.careers_url.startsWith("https://www.google.com/search?") ? "Find careers page" : "Company careers"}</a>
    </article>)}</div> : <div className="section"><p>No companies match those filters.</p></div>}
    <div className="button-row section"><button className="button" disabled={page === 0} onClick={() => setPage((value) => value - 1)}>Previous 30</button><button className="button" disabled={page + 1 >= pageCount} onClick={() => setPage((value) => value + 1)}>Next 30</button><span className="help-text">Page {page + 1} of {pageCount}</span></div>
  </>;
}

export function DirectoryRolesView({ directory }: { directory: TechDirectory }) {
  const [query, setQuery] = useState("");
  const [sector, setSector] = useState("");
  const [includeTypical, setIncludeTypical] = useState(false);
  const [page, setPage] = useState(0);
  const rolesById = useMemo(() => new Map(directory.roles.map((role) => [role.id, role])), [directory.roles]);
  const entries = useMemo(() => {
    const search = query.trim().toLocaleLowerCase();
    return directory.companies.flatMap((company) => {
      if (sector && company.sector !== sector) return [];
      return company.roles.flatMap((entry) => {
        if (!includeTypical && !entry.listed_for_company) return [];
        const role = rolesById.get(entry.role_id);
        if (!role || (search && !`${role.title} ${company.name} ${company.sector} ${company.country}`.toLocaleLowerCase().includes(search))) return [];
        return [{ company, role, listed: entry.listed_for_company }];
      });
    });
  }, [directory.companies, includeTypical, query, rolesById, sector]);
  const pageCount = Math.max(1, Math.ceil(entries.length / pageSize));
  const visible = entries.slice(page * pageSize, (page + 1) * pageSize);

  return <>
    <aside className="notice notice-warning" role="note"><span className="notice-dot" aria-hidden="true"/><div><strong>Role directory source.</strong> The provided {directory.source.edition} file lists role types, not live vacancies. “Listed for this company” follows its company-specific entries; additional sector-typical roles are not confirmed for that company.</div></aside>
    <form className="form-grid card section" role="search" onSubmit={(event) => { event.preventDefault(); setPage(0); }}>
      <div className="field"><label htmlFor="role-search">Search roles</label><input id="role-search" type="search" value={query} onChange={(event) => { setQuery(event.target.value); setPage(0); }} placeholder="Role, company, country, or sector"/></div>
      <div className="field"><label htmlFor="role-sector">Sector</label><select id="role-sector" value={sector} onChange={(event) => { setSector(event.target.value); setPage(0); }}><option value="">All sectors</option>{directory.sectors.map((item) => <option key={item.name} value={item.name}>{item.name}</option>)}</select></div>
      <div className="field field-full"><label className="check-row"><input type="checkbox" checked={includeTypical} onChange={(event) => { setIncludeTypical(event.target.checked); setPage(0); }}/>Include roles the source describes as typical for a sector</label></div>
    </form>
    <p className="help-text section">Showing {entries.length ? page * pageSize + 1 : 0}–{Math.min((page + 1) * pageSize, entries.length)} of {entries.length.toLocaleString()} role entries.</p>
    {visible.length ? <div className="grid">{visible.map(({ company, role, listed }, index) => <article className="card role-card" key={`${company.id}-${role.id}-${index}`}>
      <div className="role-meta"><span className="badge badge-muted">{listed ? "Listed for this company" : "Typical for sector"}</span><span className="badge badge-muted">{role.level}</span></div>
      <h2>{role.title}</h2><p><strong>{company.name}</strong> · {company.sector} · {company.country}</p>
      <a className="button button-small" href={company.careers_url} target="_blank" rel="noreferrer">{company.careers_url.startsWith("https://www.google.com/search?") ? "Find careers page" : "Company careers"}</a>
    </article>)}</div> : <p>No roles match those filters.</p>}
    <div className="button-row section"><button className="button" disabled={page === 0} onClick={() => setPage((value) => value - 1)}>Previous 30</button><button className="button" disabled={page + 1 >= pageCount} onClick={() => setPage((value) => value + 1)}>Next 30</button><span className="help-text">Page {page + 1} of {pageCount}</span></div>
  </>;
}
