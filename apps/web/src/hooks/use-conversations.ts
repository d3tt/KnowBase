"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { useApi } from "@/hooks/use-api";
import type { Conversation, ConversationDetail } from "@/lib/types";

export const conversationKeys = {
  list: (orgId: string) => ["conversations", orgId, "list"] as const,
  detail: (orgId: string, id: string) => ["conversations", orgId, "detail", id] as const,
};

export function useConversations(orgId: string) {
  const api = useApi();
  return useQuery({
    queryKey: conversationKeys.list(orgId),
    queryFn: async () =>
      (await api<{ items: Conversation[] }>(`/orgs/${orgId}/conversations`)).items,
  });
}

export function useConversation(orgId: string, id: string | null) {
  const api = useApi();
  return useQuery({
    queryKey: conversationKeys.detail(orgId, id ?? "none"),
    queryFn: () => api<ConversationDetail>(`/orgs/${orgId}/conversations/${id}`),
    enabled: Boolean(id),
  });
}

export function useRenameConversation(orgId: string) {
  const api = useApi();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: { id: string; title: string }) =>
      api<Conversation>(`/orgs/${orgId}/conversations/${input.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: input.title }),
      }),
    onSuccess: (conversation) => {
      queryClient.setQueryData<ConversationDetail>(
        conversationKeys.detail(orgId, conversation.id),
        (old) => (old ? { ...old, ...conversation } : old),
      );
      void queryClient.invalidateQueries({ queryKey: conversationKeys.list(orgId) });
    },
  });
}

export function useDeleteConversation(orgId: string) {
  const api = useApi();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      api<null>(`/orgs/${orgId}/conversations/${id}`, { method: "DELETE" }),
    onSuccess: (_data, id) => {
      queryClient.removeQueries({ queryKey: conversationKeys.detail(orgId, id) });
      void queryClient.invalidateQueries({ queryKey: conversationKeys.list(orgId) });
    },
  });
}
