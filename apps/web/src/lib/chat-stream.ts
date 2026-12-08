import { ApiError } from "@/lib/api-client";
import { env } from "@/lib/env";
import { readSse } from "@/lib/sse";
import type { ChatMessage, Conversation } from "@/lib/types";

export type ChatStreamEvent =
  | { type: "meta"; conversationId: string; userMessageId: string; conversation: Conversation }
  | { type: "delta"; text: string }
  | { type: "done"; message: ChatMessage }
  | { type: "error"; code: string; message: string };

export type ChatRequest = {
  orgId: string;
  question: string;
  conversationId?: string;
  collectionId?: string;
  accessToken: string | null;
  signal?: AbortSignal;
};

/** Kirim pertanyaan dan hasilkan event satu per satu saat jawaban mengalir dari server. */
export async function* streamChat(req: ChatRequest): AsyncGenerator<ChatStreamEvent> {
  const headers = new Headers({ "Content-Type": "application/json", Accept: "text/event-stream" });
  if (req.accessToken) headers.set("Authorization", `Bearer ${req.accessToken}`);

  let response: Response;
  try {
    response = await fetch(new URL(`/orgs/${req.orgId}/chat`, env.NEXT_PUBLIC_API_URL), {
      method: "POST",
      headers,
      body: JSON.stringify({
        question: req.question,
        conversation_id: req.conversationId ?? null,
        collection_id: req.collectionId ?? null,
      }),
      signal: req.signal,
    });
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === "AbortError") throw cause;
    throw new ApiError(0, "network_error", "Tidak dapat terhubung ke server.");
  }

  if (!response.ok || !response.body) {
    const body = (await response.json().catch(() => null)) as {
      error?: { code?: string; message?: string; request_id?: string };
    } | null;
    throw new ApiError(
      response.status,
      body?.error?.code ?? "http_error",
      body?.error?.message ?? `Permintaan gagal (HTTP ${response.status}).`,
      body?.error?.request_id,
    );
  }

  for await (const { event, data } of readSse(response.body)) {
    const payload = JSON.parse(data) as Record<string, unknown>;
    switch (event) {
      case "meta":
        yield {
          type: "meta",
          conversationId: payload.conversation_id as string,
          userMessageId: payload.user_message_id as string,
          conversation: payload.conversation as Conversation,
        };
        break;
      case "delta":
        yield { type: "delta", text: payload.text as string };
        break;
      case "done":
        yield { type: "done", message: payload.message as ChatMessage };
        break;
      case "error":
        yield { type: "error", code: payload.code as string, message: payload.message as string };
        break;
    }
  }
}
