"use client";

import { useQuery } from "@tanstack/react-query";

import { useAuth } from "@/components/auth/auth-provider";
import { useApi } from "@/hooks/use-api";
import type { MeResponse } from "@/lib/types";

export function useMe() {
  const api = useApi();
  const { session } = useAuth();
  return useQuery({
    queryKey: ["me", session?.user.id],
    queryFn: () => api<MeResponse>("/me"),
    enabled: Boolean(session),
  });
}
