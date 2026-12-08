import { createClient, type SupabaseClient } from "@supabase/supabase-js";

import { env } from "@/lib/env";

let client: SupabaseClient | null | undefined;

/**
 * Klien Supabase untuk browser. Hanya dipakai untuk LOGIN (Supabase Auth).
 * Semua data aplikasi diambil lewat backend FastAPI, bukan langsung dari database.
 * Mengembalikan null bila env Supabase belum diisi.
 */
export function getSupabase(): SupabaseClient | null {
  if (client !== undefined) return client;
  const url = env.NEXT_PUBLIC_SUPABASE_URL;
  const key = env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
  client =
    url && key
      ? createClient(url, key, {
          auth: {
            flowType: "pkce",
            persistSession: true,
            autoRefreshToken: true,
            detectSessionInUrl: true,
          },
        })
      : null;
  return client;
}

/** Ambil access token terbaru (supabase-js memperbaruinya otomatis sebelum kedaluwarsa). */
export async function getAccessToken(): Promise<string | undefined> {
  const supabase = getSupabase();
  if (!supabase) return undefined;
  const { data } = await supabase.auth.getSession();
  return data.session?.access_token;
}
