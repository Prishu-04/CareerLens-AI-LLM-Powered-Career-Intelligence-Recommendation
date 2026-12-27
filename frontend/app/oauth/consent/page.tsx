import SupabaseConsent from "./supabase-consent";

export default async function SupabaseConsentPage({
  searchParams,
}: {
  searchParams: Promise<{ authorization_id?: string }>;
}) {
  const { authorization_id: authorizationId = "" } = await searchParams;
  return <SupabaseConsent authorizationId={authorizationId} />;
}
