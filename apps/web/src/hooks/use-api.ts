"use client";

import { useCallback } from "react";

import { apiFetch } from "@/lib/api-client";
import { getAccessToken } from "@/lib/supabase";

/** fetch ke backend yang otomatis menyertakan token login user. */
export function useApi() {
  return useCallback(async <T>(path: string, init: RequestInit & { timeoutMs?: number } = {}) => {
    const accessToken = await getAccessToken();
    return apiFetch<T>(path, { ...init, accessToken });
  }, []);
}
