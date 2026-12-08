"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useRef, useState } from "react";

import { conversationKeys, useConversation } from "@/hooks/use-conversations";
import { ApiError } from "@/lib/api-client";
import { streamChat } from "@/lib/chat-stream";
import { getAccessToken } from "@/lib/supabase";
import type { ChatMessage, ConversationDetail } from "@/lib/types";

type LiveTurn = {
  conversationId: string | null;
  user: ChatMessage;
  assistant: ChatMessage;
};

function draft(role: ChatMessage["role"], content: string, id: string): ChatMessage {
  return {
    id,
    role,
    content,
    status: "complete",
    outcome: null,
    created_at: new Date().toISOString(),
    citations: [],
  };
}

export const STREAMING_ID = "streaming";

/**
 * Status chat untuk satu percakapan: pesan tersimpan (dari server) + giliran yang sedang mengalir.
 * `onConversationCreated` dipanggil saat server membuat percakapan baru (untuk memperbarui URL).
 */
export function useChat(
  orgId: string,
  conversationId: string | null,
  onConversationCreated: (id: string) => void,
) {
  const queryClient = useQueryClient();
  const detail = useConversation(orgId, conversationId);
  const [live, setLive] = useState<LiveTurn | null>(null);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const saved = conversationId ? (detail.data?.messages ?? []) : [];
  const showLive = live && (live.conversationId === null || live.conversationId === conversationId);
  const messages = showLive
    ? [...saved.filter((m) => m.id !== live.user.id), live.user, live.assistant]
    : saved;

  const send = useCallback(
    async (question: string, collectionId?: string) => {
      const text = question.trim();
      if (!text || abortRef.current) return false;
      setError(null);
      const controller = new AbortController();
      abortRef.current = controller;
      let currentId = conversationId;
      let turn: LiveTurn = {
        conversationId,
        user: draft("user", text, "pending-user"),
        assistant: draft("assistant", "", STREAMING_ID),
      };
      setLive(turn);

      try {
        const events = streamChat({
          orgId,
          question: text,
          conversationId: conversationId ?? undefined,
          collectionId: conversationId ? undefined : collectionId,
          accessToken: (await getAccessToken()) ?? null,
          signal: controller.signal,
        });
        for await (const event of events) {
          if (event.type === "meta") {
            currentId = event.conversationId;
            turn = {
              ...turn,
              conversationId: currentId,
              user: { ...turn.user, id: event.userMessageId },
            };
            if (!conversationId) {
              queryClient.setQueryData<ConversationDetail>(
                conversationKeys.detail(orgId, currentId),
                { ...event.conversation, messages: [] },
              );
              onConversationCreated(currentId);
            }
            setLive(turn);
            void queryClient.invalidateQueries({ queryKey: conversationKeys.list(orgId) });
          } else if (event.type === "delta") {
            turn = {
              ...turn,
              assistant: { ...turn.assistant, content: turn.assistant.content + event.text },
            };
            setLive(turn);
          } else if (event.type === "done" && currentId) {
            const final = event.message;
            const user = turn.user;
            queryClient.setQueryData<ConversationDetail>(
              conversationKeys.detail(orgId, currentId),
              (old) =>
                old
                  ? {
                      ...old,
                      messages: [...old.messages.filter((m) => m.id !== user.id), user, final],
                    }
                  : old,
            );
            setLive(null);
          } else if (event.type === "error") {
            setError(event.message);
          }
        }
        return true;
      } catch (cause) {
        if (cause instanceof DOMException && cause.name === "AbortError") return true;
        setError(cause instanceof ApiError ? cause.message : "Gagal mengirim pertanyaan.");
        return false;
      } finally {
        abortRef.current = null;
        setLive(null);
        if (currentId) {
          void queryClient.invalidateQueries({
            queryKey: conversationKeys.detail(orgId, currentId),
          });
        }
        void queryClient.invalidateQueries({ queryKey: conversationKeys.list(orgId) });
      }
    },
    [conversationId, onConversationCreated, orgId, queryClient],
  );

  const stop = useCallback(() => abortRef.current?.abort(), []);

  return {
    messages,
    loading: Boolean(conversationId) && detail.isPending,
    loadError: detail.error,
    streaming: live !== null,
    error,
    clearError: () => setError(null),
    send,
    stop,
  };
}
