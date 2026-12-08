"use client";

import { ArrowUp, Square } from "lucide-react";
import { useState, type FormEvent, type KeyboardEvent } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

export const MAX_QUESTION_CHARS = 2000;

type Props = {
  streaming: boolean;
  disabled?: boolean;
  onSend: (question: string) => Promise<boolean>;
  onStop: () => void;
};

export function ChatComposer({ streaming, disabled, onSend, onStop }: Props) {
  const [value, setValue] = useState("");
  const tooLong = value.length > MAX_QUESTION_CHARS;
  const canSend = value.trim().length > 0 && !tooLong && !streaming && !disabled;

  async function submit(event?: FormEvent) {
    event?.preventDefault();
    if (!canSend) return;
    const question = value;
    setValue("");
    const ok = await onSend(question);
    if (!ok) setValue((current) => current || question); // kembalikan teks bila gagal terkirim
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      void submit();
    }
  }

  return (
    <form onSubmit={submit}>
      <div className="relative">
        <label htmlFor="chat-question" className="sr-only">
          Pertanyaan
        </label>
        <Textarea
          id="chat-question"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Tanyakan sesuatu tentang dokumen perusahaan…"
          rows={1}
          disabled={disabled}
          aria-invalid={tooLong}
          aria-describedby="chat-question-hint"
          className="max-h-48 min-h-12 resize-none pr-14 pb-3"
        />
        <div className="absolute right-2 bottom-1.5">
          {streaming ? (
            <Button
              type="button"
              size="icon"
              variant="secondary"
              onClick={onStop}
              aria-label="Hentikan jawaban"
            >
              <Square className="fill-current" />
            </Button>
          ) : (
            <Button type="submit" size="icon" disabled={!canSend} aria-label="Kirim pertanyaan">
              <ArrowUp />
            </Button>
          )}
        </div>
      </div>
      <p
        id="chat-question-hint"
        className="mt-1.5 flex justify-between text-xs text-muted-foreground"
      >
        <span>
          Enter untuk kirim, Shift+Enter untuk baris baru. Jawaban hanya dari dokumen Anda.
        </span>
        {value.length > MAX_QUESTION_CHARS * 0.8 ? (
          <span className={tooLong ? "text-destructive" : undefined}>
            {value.length}/{MAX_QUESTION_CHARS}
          </span>
        ) : null}
      </p>
    </form>
  );
}
