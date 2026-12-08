import { z } from "zod";

/**
 * Variabel lingkungan yang boleh dibaca browser.
 * HANYA nilai publik (prefix NEXT_PUBLIC_). Jangan pernah menaruh service-role key
 * atau OpenAI key di sini: nilai NEXT_PUBLIC_ ikut terkirim ke browser.
 *
 * Next.js mengganti `process.env.NEXT_PUBLIC_*` saat build, jadi setiap variabel
 * harus ditulis lengkap (tidak bisa dibaca secara dinamis).
 */
const publicEnvSchema = z.object({
  NEXT_PUBLIC_API_URL: z.url().default("http://localhost:8000"),
  // Dipakai mulai Fase 2 (Supabase Auth). Opsional di Fase 1.
  NEXT_PUBLIC_SUPABASE_URL: z.url().optional(),
  NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: z.string().min(1).optional(),
});

export type PublicEnv = z.infer<typeof publicEnvSchema>;

export function parsePublicEnv(raw: Record<string, string | undefined>): PublicEnv {
  // String kosong dianggap "tidak diisi".
  const cleaned = Object.fromEntries(
    Object.entries(raw).map(([k, v]) => [k, v === "" ? undefined : v]),
  );
  const result = publicEnvSchema.safeParse(cleaned);
  if (!result.success) {
    throw new Error(
      `Konfigurasi environment frontend tidak valid:\n${z.prettifyError(result.error)}`,
    );
  }
  return result.data;
}

export const env = parsePublicEnv({
  NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL,
  NEXT_PUBLIC_SUPABASE_URL: process.env.NEXT_PUBLIC_SUPABASE_URL,
  NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY,
});
