"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { useApi } from "@/hooks/use-api";
import type { CollectionItem, DocumentItem, DocumentList, DocumentStatus } from "@/lib/types";

export type DocumentFilters = { q?: string; status?: DocumentStatus; collectionId?: string };

const ACTIVE: DocumentStatus[] = ["pending", "processing"];

export const documentKeys = {
  all: (orgId: string) => ["documents", orgId] as const,
  list: (orgId: string, f: DocumentFilters) => ["documents", orgId, "list", f] as const,
};

export function useDocuments(orgId: string, filters: DocumentFilters) {
  const api = useApi();
  return useQuery({
    queryKey: documentKeys.list(orgId, filters),
    queryFn: () => {
      const params = new URLSearchParams({ limit: "200" });
      if (filters.q) params.set("q", filters.q);
      if (filters.status) params.set("status", filters.status);
      if (filters.collectionId) params.set("collection_id", filters.collectionId);
      return api<DocumentList>(`/orgs/${orgId}/documents?${params}`);
    },
    // Selama ada dokumen yang sedang diproses, perbarui status otomatis tiap 3 detik.
    refetchInterval: (query) =>
      query.state.data?.items.some((d) => ACTIVE.includes(d.status)) ? 3000 : false,
  });
}

export function useCollections(orgId: string) {
  const api = useApi();
  return useQuery({
    queryKey: ["collections", orgId],
    queryFn: () => api<CollectionItem[]>(`/orgs/${orgId}/collections`),
  });
}

export function useUploadDocument(orgId: string) {
  const api = useApi();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: { file: File; collectionId?: string; title?: string }) => {
      const body = new FormData();
      body.append("file", input.file);
      if (input.collectionId) body.append("collection_id", input.collectionId);
      if (input.title) body.append("title", input.title);
      return api<DocumentItem>(`/orgs/${orgId}/documents`, {
        method: "POST",
        body,
        timeoutMs: 120_000,
      });
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: documentKeys.all(orgId) });
      void queryClient.invalidateQueries({ queryKey: ["collections", orgId] });
    },
  });
}

export function useDeleteDocument(orgId: string) {
  const api = useApi();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (documentId: string) =>
      api<null>(`/orgs/${orgId}/documents/${documentId}`, { method: "DELETE" }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: documentKeys.all(orgId) });
      void queryClient.invalidateQueries({ queryKey: ["collections", orgId] });
    },
  });
}

export function useReprocessDocument(orgId: string) {
  const api = useApi();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (documentId: string) =>
      api<DocumentItem>(`/orgs/${orgId}/documents/${documentId}/reprocess`, { method: "POST" }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: documentKeys.all(orgId) }),
  });
}

/** Minta tautan sementara (signed URL) untuk membuka PDF. */
export function useOpenDocument(orgId: string) {
  const api = useApi();
  return useMutation({
    mutationFn: async (input: { documentId: string; page?: number }) => {
      const { url } = await api<{ url: string }>(
        `/orgs/${orgId}/documents/${input.documentId}/url`,
      );
      return input.page ? `${url}#page=${input.page}` : url;
    },
  });
}
