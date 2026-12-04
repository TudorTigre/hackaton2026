// Reads the Supabase settings from environment variables.
// Real values live in .env.local (never committed). See .env.example and README.md.
export function getSupabaseEnv() {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const publishableKey = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;

  if (!url || !publishableKey) {
    throw new Error(
      "Lipsesc variabilele Supabase. Copiază .env.example în .env.local și completează-le (vezi README.md).",
    );
  }

  return { url, publishableKey };
}
