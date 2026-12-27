"use client";

import { createClient, type SupabaseClient } from "@supabase/supabase-js";
import { FormEvent, useCallback, useEffect, useState } from "react";

type OAuthDetails = {
  client?: { name?: string };
  redirect_uri?: string;
  scope?: string;
  redirect_url?: string;
};

let supabaseClientPromise: Promise<SupabaseClient | null> | null = null;
function getSupabaseClient(): Promise<SupabaseClient | null> {
  if (!supabaseClientPromise) {
    supabaseClientPromise = fetch("/api/supabase-config", { cache: "no-store" })
      .then(async (response) => {
        const config = await response.json() as { configured?: boolean; url?: string; publishableKey?: string };
        if (!config.configured || !config.url || !config.publishableKey) return null;
        return createClient(config.url, config.publishableKey);
      });
  }
  return supabaseClientPromise;
}

export default function SupabaseConsent({ authorizationId }: { authorizationId: string }) {
  const [client, setClient] = useState<SupabaseClient | null>(null);
  const [details, setDetails] = useState<OAuthDetails | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mode, setMode] = useState<"sign-in" | "sign-up">("sign-in");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  const loadAuthorization = useCallback(async (supabase: SupabaseClient, id: string) => {
    setBusy(true);
    setMessage("");
    const { data, error } = await supabase.auth.oauth.getAuthorizationDetails(id);
    setBusy(false);
    if (error) {
      setMessage(error.message);
      return;
    }
    const result = data as OAuthDetails;
    if (result.redirect_url) {
      window.location.assign(result.redirect_url);
      return;
    }
    setDetails(result);
  }, []);

  useEffect(() => {
    void getSupabaseClient()
      .then((supabase) => {
        if (supabase) setClient(supabase);
        else setMessage("Supabase sign-in is not configured yet.");
      })
      .catch(() => setMessage("Could not load the Supabase sign-in configuration."));
  }, []);

  useEffect(() => {
    if (!client || !authorizationId) return;
    void client.auth.getSession().then(({ data, error }) => {
      if (error) setMessage(error.message);
      else if (data.session) void loadAuthorization(client, authorizationId);
    });
  }, [client, authorizationId, loadAuthorization]);

  const authenticate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!client) return;
    setBusy(true);
    setMessage("");
    if (mode === "sign-in") {
      const { error } = await client.auth.signInWithPassword({ email, password });
      setBusy(false);
      if (error) setMessage(error.message);
      else await loadAuthorization(client, authorizationId);
      return;
    }
    const { data, error } = await client.auth.signUp({
      email,
      password,
      options: { emailRedirectTo: window.location.href },
    });
    setBusy(false);
    if (error) setMessage(error.message);
    else if (data.session) await loadAuthorization(client, authorizationId);
    else setMessage("Check your email to confirm your account, then return here to continue.");
  };

  const authenticateWithProvider = async (provider: "google" | "azure" | "github") => {
    if (!client) return;
    setBusy(true);
    setMessage("");
    const { data, error } = await client.auth.signInWithOAuth({
      provider,
      options: {
        redirectTo: window.location.href,
        skipBrowserRedirect: true,
        ...(provider === "azure" ? { scopes: "email" } : {}),
      },
    });
    setBusy(false);
    if (error) setMessage(error.message);
    else if (data.url) window.location.assign(data.url);
    else setMessage("The identity provider did not return a sign-in URL.");
  };

  const decide = async (approve: boolean) => {
    if (!client || !authorizationId) return;
    setBusy(true);
    setMessage("");
    const result = approve
      ? await client.auth.oauth.approveAuthorization(authorizationId)
      : await client.auth.oauth.denyAuthorization(authorizationId);
    setBusy(false);
    if (result.error) setMessage(result.error.message);
    else window.location.assign(result.data.redirect_url);
  };

  const scopes = details?.scope?.split(/\s+/).filter(Boolean) ?? [];
  return <main id="main" className="page-wrap">
    <div className="page-heading"><div><p className="eyebrow">Secure authorization</p><h1>CareerLens sign-in</h1><p>Sign in with your Supabase account to continue. Review the access request before approving it.</p></div></div>
    {!authorizationId && <div className="notice notice-error" role="alert"><span className="notice-dot"/><p>This authorization request is missing its ID. Start sign-in again from CareerLens.</p></div>}
    {details ? <section className="card" aria-labelledby="request-title">
      <h2 id="request-title">Authorize {details.client?.name ?? "CareerLens"}</h2>
      <p>CareerLens requests access to your Supabase identity.</p>
      {details.redirect_uri && <p className="help-text">Return address: <code>{details.redirect_uri}</code></p>}
      {scopes.length > 0 && <><h3>Requested permissions</h3><ul>{scopes.map((scope) => <li key={scope}>{scope}</li>)}</ul></>}
      <div className="button-row section"><button className="button button-primary" disabled={busy} onClick={() => void decide(true)}>Approve</button><button className="button" disabled={busy} onClick={() => void decide(false)}>Deny</button></div>
    </section> : client && authorizationId ? <section className="card" aria-labelledby="account-title">
      <h2 id="account-title">{mode === "sign-in" ? "Sign in" : "Create an account"}</h2>
      <p>Choose a provider connected to your Supabase project, or use email and password.</p>
      <div className="button-row section" aria-label="Sign in with a provider"><button className="button" disabled={busy} onClick={() => void authenticateWithProvider("google")}>Continue with Google</button><button className="button" disabled={busy} onClick={() => void authenticateWithProvider("azure")}>Continue with Microsoft</button><button className="button" disabled={busy} onClick={() => void authenticateWithProvider("github")}>Continue with GitHub</button></div>
      <div className="divider section" role="separator"><span>or use email</span></div>
      <form className="section" onSubmit={(event) => void authenticate(event)}>
        <div className="field"><label htmlFor="supabase-email">Email</label><input id="supabase-email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)}/></div>
        <div className="field section"><label htmlFor="supabase-password">Password</label><input id="supabase-password" type="password" autoComplete={mode === "sign-in" ? "current-password" : "new-password"} minLength={8} required value={password} onChange={(event) => setPassword(event.target.value)}/></div>
        <div className="button-row section"><button className="button button-primary" disabled={busy || !authorizationId}>{busy ? "Please wait…" : mode === "sign-in" ? "Sign in" : "Create account"}</button><button type="button" className="button" disabled={busy} onClick={() => { setMode(mode === "sign-in" ? "sign-up" : "sign-in"); setMessage(""); }}>{mode === "sign-in" ? "Create account" : "Back to sign in"}</button></div>
      </form>
    </section> : !message ? <p role="status">Loading sign-in…</p> : null}
    {message && <p role="status" className="section">{message}</p>}
  </main>;
}
