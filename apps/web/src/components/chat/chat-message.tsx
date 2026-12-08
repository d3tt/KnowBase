"use client";

import { AlertTriangle, Check, Copy, FileSearch, Sparkles } from "lucide-react";
import { useState } from "react";

import { AnswerText } from "@/components/chat/answer-text";
import { Button } from "@/components/ui/button";
import { STREAMING_ID } from "@/hooks/use-chat";
import { formatForClipboard } from "@/lib/chat-format";
import type { ChatMessage as Message } from "@/lib/types";
import { cn } from "@/lib/utils";

type Props = {
  message: Message;
  selected: boolean;
  activeCitation: number | null;
  onShowSources: (n: number | null) => void;
};

export function ChatMessage({ message, selected, activeCitation, onShowSources }: Props) {
  const [copied, setCopied] = useState(false);

  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-primary px-4 py-2.5 whitespace-pre-wrap text-primary-foreground">
          {message.content}
        </div>
      </div>
    );
  }

  const streaming = message.id === STREAMING_ID;
  const failed = message.status === "error";
  const insufficient = message.outcome === "insufficient" || message.outcome === "no_sources";
  const numbers = message.citations.map((c) => c.source_number);

  async function copy() {
    await navigator.clipboard.writeText(formatForClipboard(message));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <div className="flex gap-3">
      <div
        className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full border bg-muted"
        aria-hidden
      >
        <Sparkles className="size-3.5" />
      </div>
      <div className="flex min-w-0 flex-1 flex-col gap-2">
        <div
          className={cn(
            "rounded-2xl rounded-tl-sm border px-4 py-3",
            selected && "border-primary/60",
            failed && "border-destructive/50 bg-destructive/5",
            insufficient && "bg-muted/50",
          )}
        >
          {streaming && !message.content ? (
            <p className="flex items-center gap-2 text-sm text-muted-foreground" role="status">
              <span className="inline-flex gap-1" aria-hidden>
                <span className="size-1.5 animate-bounce rounded-full bg-current [animation-delay:-0.3s]" />
                <span className="size-1.5 animate-bounce rounded-full bg-current [animation-delay:-0.15s]" />
                <span className="size-1.5 animate-bounce rounded-full bg-current" />
              </span>
              Mencari di dokumen…
            </p>
          ) : (
            <AnswerText
              text={message.content}
              citationNumbers={numbers}
              activeCitation={selected ? activeCitation : null}
              onCitationClick={(n) => onShowSources(n)}
            />
          )}
          {failed ? (
            <p className="mt-2 flex items-center gap-1.5 text-xs text-destructive">
              <AlertTriangle className="size-3.5" aria-hidden />
              Jawaban tidak selesai. Silakan coba tanyakan lagi.
            </p>
          ) : null}
        </div>
        {!streaming && !failed ? (
          <div className="flex flex-wrap items-center gap-1">
            {numbers.length ? (
              <Button
                variant={selected ? "secondary" : "ghost"}
                size="sm"
                className="h-7 text-xs"
                onClick={() => onShowSources(null)}
              >
                <FileSearch aria-hidden />
                {numbers.length} sumber
              </Button>
            ) : null}
            <Button
              variant="ghost"
              size="sm"
              className="h-7 text-xs"
              onClick={copy}
              aria-label="Salin jawaban"
            >
              {copied ? <Check aria-hidden /> : <Copy aria-hidden />}
              {copied ? "Tersalin" : "Salin"}
            </Button>
          </div>
        ) : null}
      </div>
    </div>
  );
}
