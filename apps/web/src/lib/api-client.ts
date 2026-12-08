import { env } from "@/lib/env";

/**
 * Bentuk error standar yang dikirim backend FastAPI:
 * { "error": { "code": "...", "message": "...", "request_id": "..." } }
 */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly requestId?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type ApiFetchOptions = RequestInit & {
  /** Batas waktu request dalam milidetik. */
  timeoutMs?: number;
  /** Diisi mulai Fase 2: access token Supabase. */
  accessToken?: string;
  baseUrl?: string;
};

export async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<T> {
  const { timeoutMs = 15_000, accessToken, baseUrl = env.NEXT_PUBLIC_API_URL, ...init } = options;

  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);

  let response: Response;
  try {
    response = await fetch(new URL(path, baseUrl), {
      ...init,
      headers,
      signal: init.signal ?? AbortSignal.timeout(timeoutMs),
    });
  } catch (cause) {
    const isTimeout = cause instanceof DOMException && cause.name === "TimeoutError";
    throw new ApiError(
      0,
      isTimeout ? "timeout" : "network_error",
      isTimeout
        ? "Server tidak merespons tepat waktu."
        : "Tidak dapat terhubung ke server. Periksa koneksi atau pastikan backend berjalan.",
    );
  }

  const body: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const err = (
      body as { error?: { code?: string; message?: string; request_id?: string } } | null
    )?.error;
    throw new ApiError(
      response.status,
      err?.code ?? "http_error",
      err?.message ?? `Permintaan gagal (HTTP ${response.status}).`,
      err?.request_id,
    );
  }

  return body as T;
}
