import { createClient, type SupabaseClient } from "@supabase/supabase-js";

let supabaseClientPromise: Promise<SupabaseClient | null> | null = null;
export function getSupabaseClient(): Promise<SupabaseClient | null> {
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
