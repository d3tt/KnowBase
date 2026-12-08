"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { useApi } from "@/hooks/use-api";
import { documentKeys } from "@/hooks/use-documents";
import type {
  CollectionItem,
  DocumentItem,
  Invitation,
  InvitationCreated,
  Member,
  Role,
} from "@/lib/types";

const json = (body: unknown) => ({
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

// --- koleksi -------------------------------------------------------------------------------

export function useCollectionMutations(orgId: string) {
  const api = useApi();
  const queryClient = useQueryClient();
  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ["collections", orgId] });
    void queryClient.invalidateQueries({ queryKey: documentKeys.all(orgId) });
  };
  const create = useMutation({
    mutationFn: (input: { name: string; description?: string | null }) =>
      api<CollectionItem>(`/orgs/${orgId}/collections`, { method: "POST", ...json(input) }),
    onSuccess: refresh,
  });
  const update = useMutation({
    mutationFn: ({ id, ...input }: { id: string; name: string; description: string | null }) =>
      api<CollectionItem>(`/orgs/${orgId}/collections/${id}`, { method: "PATCH", ...json(input) }),
    onSuccess: refresh,
  });
  const remove = useMutation({
    mutationFn: (id: string) => api<null>(`/orgs/${orgId}/collections/${id}`, { method: "DELETE" }),
    onSuccess: refresh,
  });
  return { create, update, remove };
}

export function useUpdateDocument(orgId: string) {
  const api = useApi();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...input }: { id: string; title?: string; collection_id?: string }) =>
      api<DocumentItem>(`/orgs/${orgId}/documents/${id}`, { method: "PATCH", ...json(input) }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: documentKeys.all(orgId) });
      void queryClient.invalidateQueries({ queryKey: ["collections", orgId] });
    },
  });
}

// --- anggota -------------------------------------------------------------------------------

export function useMembers(orgId: string) {
  const api = useApi();
  return useQuery({
    queryKey: ["members", orgId],
    queryFn: () => api<Member[]>(`/orgs/${orgId}/members`),
  });
}

export function useMemberMutations(orgId: string) {
  const api = useApi();
  const queryClient = useQueryClient();
  const refresh = () => void queryClient.invalidateQueries({ queryKey: ["members", orgId] });
  const changeRole = useMutation({
    mutationFn: (input: { userId: string; role: Role }) =>
      api<Member>(`/orgs/${orgId}/members/${input.userId}`, {
        method: "PATCH",
        ...json({ role: input.role }),
      }),
    onSuccess: refresh,
  });
  const remove = useMutation({
    mutationFn: (userId: string) =>
      api<null>(`/orgs/${orgId}/members/${userId}`, { method: "DELETE" }),
    onSuccess: refresh,
  });
  return { changeRole, remove };
}

export function useRenameOrganization(orgId: string) {
  const api = useApi();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (name: string) =>
      api<unknown>(`/orgs/${orgId}`, { method: "PATCH", ...json({ name }) }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["me"] }),
  });
}

// --- undangan ------------------------------------------------------------------------------

export function useInvitations(orgId: string, enabled: boolean) {
  const api = useApi();
  return useQuery({
    queryKey: ["invitations", orgId],
    queryFn: () => api<Invitation[]>(`/orgs/${orgId}/invitations`),
    enabled,
  });
}

export function useInvitationMutations(orgId: string) {
  const api = useApi();
  const queryClient = useQueryClient();
  const refresh = () => void queryClient.invalidateQueries({ queryKey: ["invitations", orgId] });
  const create = useMutation({
    mutationFn: (input: { email: string; role: "admin" | "member" }) =>
      api<InvitationCreated>(`/orgs/${orgId}/invitations`, { method: "POST", ...json(input) }),
    onSuccess: refresh,
  });
  const revoke = useMutation({
    mutationFn: (id: string) => api<null>(`/orgs/${orgId}/invitations/${id}`, { method: "DELETE" }),
    onSuccess: refresh,
  });
  return { create, revoke };
}
