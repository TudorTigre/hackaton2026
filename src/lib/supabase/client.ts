// Supabase client for code that runs in the browser ("use client" components).
// Not used by any page yet: tables and login come in milestone V1-1.
import { createBrowserClient } from "@supabase/ssr";
import { getSupabaseEnv } from "./env";

export function createClient() {
  const { url, publishableKey } = getSupabaseEnv();
  return createBrowserClient(url, publishableKey);
}
