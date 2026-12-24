"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getReadiness, type ReadinessResponse } from "@/lib/api/client";

type LoadState = "checking" | "available" | "unavailable";

export default function HomePage() {
  const [state, setState] = useState<LoadState>("checking");
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);

  useEffect(() => {
    let active = true;
    getReadiness()
      .then((result) => {
        if (!active) return;
        setReadiness(result);
        setState(result.status === "ready" ? "available" : "unavailable");
      })
      .catch(() => {
        if (active) setState("unavailable");
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <main className="page-shell">
      <header className="site-header">
        <Link className="brand" href="/" aria-label="CareerLens AI home">
          <span className="brand-mark" aria-hidden="true">C</span>
          <span>CareerLens <span className="brand-ai">AI</span></span>
        </Link>
        <span className="phase-tag">Foundation phase</span>
      </header>

      <section className="intro" aria-labelledby="page-title">
        <p className="eyebrow">Career intelligence for students</p>
        <h1 id="page-title">Make your next career decision with clearer evidence.</h1>
        <p className="intro-copy">
          CareerLens is an independent student decision-support project. Recommendations are
          intended to explain role relevance—not predict hiring outcomes.
        </p>
        <div className="notice" role="note">
          <span className="notice-dot" aria-hidden="true" />
          <p>
            This foundation build does not yet provide career modules. No profile or resume data
            is collected here.
          </p>
        </div>
      </section>

      <section className="status-card" aria-labelledby="status-title" aria-live="polite">
        <div>
          <p className="eyebrow">Local service check</p>
          <h2 id="status-title">API readiness</h2>
          <p className="status-detail">
            {state === "checking" && "Checking the local API…"}
            {state === "available" &&
              (readiness?.checks.cache === false
                ? "API is ready; the optional cache is unavailable."
                : "API is ready. Required dependency checks passed.")}
            {state === "unavailable" && "API or a required local dependency is unavailable."}
          </p>
        </div>
        <span className={`status-pill status-${state}`}>
          <span className="status-indicator" aria-hidden="true" />
          {state === "checking" ? "Checking" : state === "available" ? "Ready" : "Unavailable"}
        </span>
        {readiness && state === "unavailable" && (
          <ul className="check-list" aria-label="Dependency availability">
            {Object.entries(readiness.checks).map(([name, available]) => (
              <li key={name}>
                <span>{name === "database" ? "Database" : "Cache"}</span>
                <span>{available ? "Available" : "Unavailable"}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <footer className="site-footer">
        <p>Independent project · Not affiliated with ONE CAREER</p>
        <p>CareerLens AI · Local development foundation</p>
      </footer>
    </main>
  );
}
