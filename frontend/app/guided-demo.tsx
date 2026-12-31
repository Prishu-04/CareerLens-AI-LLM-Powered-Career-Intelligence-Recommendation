"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { api, type Schema } from "@/lib/api/client";

type Profile = Schema["ProfileView"];
type Ranking = Schema["Ranking"];
type Gap = Schema["Gap"];
type Insight = Schema["Insight"];
type DemoData = { profile?: Profile; ranking?: Ranking; metrics?: Schema["DemoMetrics"] };

const stages = [
  { title: "Synthetic student profile", intro: "See how interests and explicitly confirmed evidence form an exploration profile." },
  { title: "Resume intelligence", intro: "Review how a source excerpt can be checked before a claim is accepted." },
  { title: "Role recommendations", intro: "Read backend-ranked examples and their relative relevance explanations." },
  { title: "Skill gap", intro: "Keep matched, self-reported and not-yet-evidenced skills distinct." },
  { title: "Company intelligence", intro: "Inspect the review count, time window and source context behind a summary." },
  { title: "Grounded AI Copilot", intro: "See a verified synthetic citation and an example where evidence is insufficient." },
] as const;

export function GuidedDemo({ data }: { data: DemoData }) {
  const [stage, setStage] = useState(0);
  const [complete, setComplete] = useState(false);
  const [gap, setGap] = useState<Gap | null>(null);
  const [gapError, setGapError] = useState("");
  const [insight, setInsight] = useState<Insight | null>(null);
  const [companyName, setCompanyName] = useState("");
  const [companyError, setCompanyError] = useState("");
  const [answers, setAnswers] = useState<Schema["Answer"][] | null>(null);
  const [copilotError, setCopilotError] = useState("");
  const copilotStarted = useRef(false);

  const profile = data.profile;
  const ranking = data.ranking;
  const firstRole = ranking?.results[0]?.role;

  useEffect(() => {
    if (stage !== 3 || !firstRole) return;
    const controller = new AbortController();
    void api<Gap>(`/demo/skill-gap?role_id=${encodeURIComponent(firstRole.role_id)}&synthetic=true`, { signal: controller.signal })
      .then(setGap)
      .catch((error: unknown) => { if (!(error instanceof DOMException && error.name === "AbortError")) setGapError(error instanceof Error ? error.message : "The synthetic skill comparison is unavailable."); });
    return () => controller.abort();
  }, [firstRole, stage]);

  useEffect(() => {
    if (stage !== 4 || insight) return;
    const controller = new AbortController();
    void api<Schema["Company"][]>("/companies?limit=1", { signal: controller.signal })
      .then(async (companies) => {
        const company = companies[0];
        if (!company) throw new Error("No synthetic company records are available.");
        const result = await api<Insight>(`/companies/${encodeURIComponent(company.id)}/insights?limit=10`, { signal: controller.signal });
        setCompanyName(company.name);
        setInsight(result);
      })
      .catch((error: unknown) => { if (!(error instanceof DOMException && error.name === "AbortError")) setCompanyError(error instanceof Error ? error.message : "Synthetic company evidence is unavailable."); });
    return () => controller.abort();
  }, [insight, stage]);

  useEffect(() => {
    if (stage !== 5 || copilotStarted.current) return;
    copilotStarted.current = true;
    const questions = [
      "Which Mobile guide covers Swift?",
      "What did this student personally achieve in a private resume?",
    ];
    void Promise.all(questions.map((question) => api<Schema["Answer"]>("/demo/chat", {
      method: "POST",
      body: { question, synthetic: true, consent: false },
    }))).then(setAnswers).catch((error: unknown) => setCopilotError(error instanceof Error ? error.message : "The synthetic Copilot example is unavailable."));
  }, [stage]);

  const restart = () => { setStage(0); setComplete(false); };
  const next = () => {
    if (stage === stages.length - 1) setComplete(true);
    else setStage((value) => value + 1);
  };
  const previous = () => {
    if (complete) setComplete(false);
    else setStage((value) => Math.max(0, value - 1));
  };

  if (complete) return <section className="guided-demo card" aria-labelledby="demo-complete-title">
    <span className="badge badge-synthetic">Synthetic demo complete</span>
    <h2 id="demo-complete-title">You’ve seen the evidence-first workflow.</h2>
    <p>CareerLens keeps source evidence and uncertainty visible across profiles, role relevance, skill comparisons, company reviews and grounded answers.</p>
    <div className="button-row"><Link className="button button-primary" href="/sign-in">Administrator sign in</Link><Link className="button" href="/occupations">Browse real O*NET records</Link></div>
    <div className="button-row section"><button className="button button-small" onClick={restart}>Restart demo</button><Link className="button button-small" href="/">Exit demo</Link></div>
  </section>;

  return <section className="guided-demo" aria-labelledby="guided-stage-title">
    <div className="guided-demo-progress">
      <div><span className="eyebrow">Guided synthetic demo</span><p className="tiny muted">Stage {stage + 1} of {stages.length}</p></div>
      <progress className="progress" aria-label="Demo progress" max={stages.length} value={stage + 1}/>
    </div>
    <article className="card guided-stage">
      <div className="role-meta"><span className="badge badge-synthetic">Synthetic example</span><span className="badge badge-muted">{String(data.metrics?.label ?? "Fictional catalog")}</span></div>
      <h2 id="guided-stage-title">{stages[stage].title}</h2>
      <p>{stages[stage].intro}</p>

      {stage === 0 && <div className="demo-stage-body grid grid-two">
        <section className="card"><p className="eyebrow">Example profile</p><h3>Interests and preferences</h3><div className="skill-list section">{Array.isArray(profile?.preferences.interests) && profile.preferences.interests.map((interest) => typeof interest === "string" ? <span className="skill-chip" key={interest}>{interest}</span> : null)}</div><p>Education: {profile?.confirmed_sections?.education?.join(", ") || "unknown · not returned by the demo profile"}</p><p className="help-text">Preferences and any education evidence above come from the synthetic demo profile endpoint.</p></section>
        <section className="card"><p className="eyebrow">Evidence state</p><h3>Sample skills</h3><div className="skill-list section">{profile?.confirmed_skills.map((skill) => <span className="skill-chip matched" key={skill}>{skill} · confirmed</span>)}{Object.entries(profile?.reports ?? {}).map(([skill, state]) => <span className="skill-chip" key={skill}>{skill} · {state.replaceAll("_", " ")}</span>)}</div><p className="help-text">An empty list means no confirmed demo skills were returned; it does not mean the student lacks skills. Reports are shown separately from confirmed skills.</p></section>
      </div>}

      {stage === 1 && <div className="demo-stage-body card">
        <p className="eyebrow">Illustrative synthetic source excerpt</p>
        <blockquote className="quote">“Built a small data dashboard in Python for a course project.”</blockquote>
        <div className="list section"><div className="list-item"><strong>Candidate claim</strong><span>Python project · pending review</span></div><div className="list-item"><strong>Evidence</strong><span>Illustrative excerpt only; not a real upload or extraction result</span></div></div>
        <p className="help-text">No resume file is sent, stored or extracted in this guest demo. The real private upload flow requires sign-in and uses the backend’s ownership-aware APIs.</p>
      </div>}

      {stage === 2 && <div className="demo-stage-body">
        {ranking?.results.length ? <div className="grid">{ranking.results.slice(0, 3).map((item) => <article className="card role-card" key={item.role.role_id}><div className="role-meta"><span className="badge badge-synthetic">Synthetic role</span><span className="badge badge-muted">Backend rank {item.rank}</span></div><h3>{item.role.title}</h3><p>{item.explanation}</p><p className="tiny muted">Relative relevance: {item.relevance_score} · score meaning: {ranking.score_meaning}</p><div className="skill-list">{item.gap.matched.slice(0, 3).map((skill) => <span className="skill-chip matched" key={skill}>{skill} · matched</span>)}{item.gap.not_evidenced.slice(0, 3).map((skill) => <span className="skill-chip missing" key={skill}>{skill} · not yet evidenced</span>)}</div></article>)}</div> : <p role="status">The demo API returned no synthetic recommendations. No sample ranking is substituted.</p>}
        <p className="help-text section">The order and explanations above come directly from the backend ranking response. Relevance is not a hiring probability.</p>
      </div>}

      {stage === 3 && <div className="demo-stage-body grid grid-two">
        {gap ? <><section className="card"><p className="eyebrow">Matched</p><h3>Evidence returned by the API</h3><div className="skill-list section">{gap.matched.map((skill) => <span className="skill-chip matched" key={skill}>{skill} · matched</span>)}</div>{!gap.matched.length && <p>No confirmed matches were returned.</p>}</section><section className="card"><p className="eyebrow">Unknown and self-report</p><h3>Not yet evidenced</h3><div className="skill-list section">{gap.not_evidenced.map((skill) => <span className="skill-chip missing" key={skill}>{skill} · not yet evidenced</span>)}</div><p>Self-reported only: {gap.self_reported_only.join(", ") || "none returned"}. Missing-as-self-reported: {gap.self_reported_missing.join(", ") || "none returned"}.</p></section></> : gapError ? <p role="alert">{gapError}</p> : <p role="status">Loading the synthetic role comparison…</p>}
      </div>}

      {stage === 4 && <div className="demo-stage-body">
        {insight ? <><div className="grid grid-two"><section className="card"><p className="eyebrow">{companyName}</p><h3>Evidence context</h3><p>{insight.count} synthetic review records · {insight.starts ?? "date not returned"} to {insight.ends ?? "date not returned"}</p><p>Source scope: {insight.source_scope}</p><p>Analysis: {insight.protocol}</p></section><section className="card"><p className="eyebrow">Summary limits</p><h3>{insight.low_sample ? "Low sample; themes suppressed" : "Themes returned for this sample"}</h3><ul>{insight.themes.map((theme, index) => <li key={index}>{Object.entries(theme).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : value}`).join(" · ")}</li>)}</ul></section></div>{insight.reviews[0] && <blockquote className="quote section">“{insight.reviews[0].text}”<footer className="tiny muted">{insight.reviews[0].date} · {insight.reviews[0].attribution} · {insight.reviews[0].license} · {insight.reviews[0].source_version}</footer></blockquote>}</> : companyError ? <p role="alert">{companyError}</p> : <p role="status">Loading synthetic company evidence…</p>}
      </div>}

      {stage === 5 && <div className="demo-stage-body">
        {answers ? <div className="grid grid-two">{answers.map((answer, index) => <article className="card" key={index}><p className="eyebrow">{index === 0 ? "Verified answer example" : "Insufficient evidence example"}</p><h3>{answer.status === "answered" ? answer.answer : answer.status === "abstained" ? "The Copilot abstains" : "The example is unavailable"}</h3><p>{answer.status} · {answer.reason} · {answer.model}</p>{answer.citations.map((citation) => <details className="citation-details" key={citation.chunk_id}><summary>Inspect validated source: {citation.title}</summary><p>{citation.document_id} · {citation.effective_date} · {citation.version}</p><blockquote className="quote">“{citation.quote}”</blockquote></details>)}{answer.status === "abstained" && <p className="help-text">No answer or citation was supplied because the public synthetic corpus did not support this question.</p>}</article>)}</div> : copilotError ? <p role="alert">{copilotError}</p> : <p role="status">Checking the two fixed synthetic questions against the demo endpoint…</p>}
        <p className="help-text section">Both examples use the stateless synthetic-only API. The browser does not call an LLM provider or send private student data.</p>
      </div>}
    </article>

    <nav className="guided-demo-controls" aria-label="Demo controls">
      <div className="button-row"><button className="button" type="button" onClick={previous} disabled={stage === 0}>Previous</button><button className="button" type="button" onClick={next}>{stage === stages.length - 1 ? "Finish demo" : "Next"}</button><button className="button button-quiet" type="button" onClick={() => { if (stage === stages.length - 1) setComplete(true); else setStage((value) => value + 1); }}>Skip stage</button></div>
      <div className="button-row"><button className="button button-small" type="button" onClick={restart}>Restart</button><Link className="button button-small" href="/">Exit demo</Link></div>
    </nav>
  </section>;
}
