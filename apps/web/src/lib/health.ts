import { z } from "zod";
import { apiFetch } from "@/lib/api-client";

export const healthSchema = z.object({
  status: z.literal("ok"),
  service: z.string(),
  version: z.string(),
  environment: z.string(),
});

export type Health = z.infer<typeof healthSchema>;

/** Panggil GET /health di backend dan validasi bentuk jawabannya. */
export async function fetchHealth(): Promise<Health> {
  const data = await apiFetch<unknown>("/health", { timeoutMs: 5_000 });
  return healthSchema.parse(data);
}
