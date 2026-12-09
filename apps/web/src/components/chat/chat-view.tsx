"use client";

import { AlertCircle, FileSearch, History } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useOrg } from "@/components/app/org-provider";
import { LogoMark } from "@/components/brand/logo";
import { ChatComposer } from "@/components/chat/chat-composer";
import { ChatMessage } from "@/components/chat/chat-message";
import { ConversationList } from "@/components/chat/conversation-list";
import { SourcesPanel } from "@/components/chat/sources-panel";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import { useChat } from "@/hooks/use-chat";
import { useCollections, useDocuments } from "@/hooks/use-documents";
import { EXAMPLE_QUESTIONS } from "@/lib/chat-format";

const ALL = "all";
const WIDE = "(min-width: 1280px)";

function setUrl(id: string | null, mode: "push" | "replace") {
  const url = id ? `/chat?c=${id}` : "/chat";
  if (mode === "push") window.history.pushState(null, "", url);
  else window.history.replaceState(null, "", url);
}

export function ChatView() {
  const { org } = useOrg();
  const activeId = useSearchParams().get("c");
  const onCreated = useCallback((id: string) => setUrl(id, "replace"), []);
  const chat = useChat(org.id, activeId, onCreated);
  const collections = useCollections(org.id);
  const readyDocs = useDocuments(org.id, { status: "ready" });
  const [collectionId, setCollectionId] = useState(ALL);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const [selection, setSelection] = useState<{ messageId: string; n: number | null } | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const stickToBottom = useRef(true);

  const { messages } = chat;
  const lastWithSources = useMemo(
    () => [...messages].reverse().find((m) => m.role === "assistant" && m.citations.length),
    [messages],
  );
  const selectedMessage =
    messages.find((m) => m.id === selection?.messageId) ?? lastWithSources ?? null;
  const activeCitation =
    selection && selection.messageId === selectedMessage?.id ? selection.n : null;

  const lastContent = messages.at(-1)?.content;
  useEffect(() => {
    const el = scrollRef.current;
    if (el && stickToBottom.current) el.scrollTop = el.scrollHeight;
  }, [messages.length, lastContent]);

  function select(id: string | null) {
    if (chat.streaming) chat.stop();
    setSelection(null);
    setHistoryOpen(false);
    chat.clearError();
    stickToBottom.current = true;
    setUrl(id, "push");
  }

  function showSources(messageId: string, n: number | null) {
    setSelection({ messageId, n });
    if (!window.matchMedia(WIDE).matches) setSourcesOpen(true);
  }

  const noDocuments = readyDocs.isSuccess && readyDocs.data.total === 0;
  const sources = (
    <SourcesPanel
      orgId={org.id}
      citations={selectedMessage?.citations ?? []}
      active={activeCitation}
      onSelect={(n) => selectedMessage && setSelection({ messageId: selectedMessage.id, n })}
    />
  );
  const history = <ConversationList orgId={org.id} activeId={activeId} onSelect={select} />;

  return (
    <div className="-mx-4 -my-6 flex h-[calc(100svh-3.5rem)] md:-mx-8">
      <aside
        aria-label="Riwayat percakapan"
        className="hidden w-64 shrink-0 border-r bg-card/60 p-3 lg:block"
      >
        {history}
      </aside>

      <section className="flex min-w-0 flex-1 flex-col" aria-label="Percakapan">
        <div className="flex items-center gap-2 border-b px-4 py-2 lg:hidden">
          <Button variant="outline" size="sm" onClick={() => setHistoryOpen(true)}>
            <History aria-hidden />
            Riwayat
          </Button>
          <div className="flex-1" />
          {selectedMessage ? (
            <Button
              variant="outline"
              size="sm"
              className="xl:hidden"
              onClick={() => setSourcesOpen(true)}
            >
              <FileSearch aria-hidden />
              Sumber
            </Button>
          ) : null}
        </div>

        <div
          ref={scrollRef}
          className="min-h-0 flex-1 overflow-y-auto"
          onScroll={(e) => {
            const el = e.currentTarget;
            stickToBottom.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
          }}
        >
          <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-6">
            {messages.length > 0 ? <h1 className="sr-only">Chat</h1> : null}
            {chat.loading ? (
              <div className="flex flex-col gap-4" aria-label="Memuat percakapan">
                <Skeleton className="ml-auto h-10 w-2/3" />
                <Skeleton className="h-24 w-full" />
              </div>
            ) : chat.loadError ? (
              <Alert variant="destructive">
                <AlertCircle aria-hidden />
                <AlertTitle>Percakapan tidak ditemukan</AlertTitle>
                <AlertDescription>
                  Mungkin sudah dihapus.{" "}
                  <button type="button" className="underline" onClick={() => select(null)}>
                    Mulai percakapan baru
                  </button>
                </AlertDescription>
              </Alert>
            ) : messages.length === 0 ? (
              <div className="flex flex-col items-center gap-6 py-10 text-center">
                <LogoMark className="size-12 text-ink dark:text-foreground" />
                <div className="flex flex-col gap-1">
                  <h1 className="text-3xl font-bold tracking-tight text-ink dark:text-foreground">
                    Tanya dokumen perusahaan
                  </h1>
                  <p className="text-muted-foreground">
                    Jawaban disusun hanya dari dokumen {org.name}, lengkap dengan sumber dan
                    halamannya.
                  </p>
                </div>
                {noDocuments ? (
                  <Alert className="max-w-md text-left">
                    <AlertCircle aria-hidden />
                    <AlertTitle>Belum ada dokumen yang siap</AlertTitle>
                    <AlertDescription>
                      <span>
                        Unggah PDF di halaman{" "}
                        <Link href="/documents" className="underline">
                          Dokumen
                        </Link>{" "}
                        terlebih dahulu.
                      </span>
                    </AlertDescription>
                  </Alert>
                ) : (
                  <ul className="grid w-full max-w-xl gap-2 sm:grid-cols-1">
                    {EXAMPLE_QUESTIONS.map((q) => (
                      <li key={q}>
                        <button
                          type="button"
                          className="w-full rounded-lg border bg-card px-4 py-3 text-left text-sm transition-colors hover:border-primary/40 hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
                          onClick={() =>
                            void chat.send(q, collectionId === ALL ? undefined : collectionId)
                          }
                        >
                          {q}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ) : (
              messages.map((m) => (
                <ChatMessage
                  key={m.id}
                  message={m}
                  selected={m.id === selectedMessage?.id}
                  activeCitation={activeCitation}
                  onShowSources={(n) => showSources(m.id, n)}
                />
              ))
            )}
            {chat.error ? (
              <Alert variant="destructive" role="alert">
                <AlertCircle aria-hidden />
                <AlertTitle>Gagal mendapatkan jawaban</AlertTitle>
                <AlertDescription>{chat.error}</AlertDescription>
              </Alert>
            ) : null}
          </div>
        </div>

        <div className="border-t bg-background px-4 py-3">
          <div className="mx-auto flex w-full max-w-3xl flex-col gap-2">
            {!activeId && collections.data && collections.data.length > 1 ? (
              <div className="flex items-center gap-2 text-sm">
                <span className="text-muted-foreground" id="collection-label">
                  Cari di:
                </span>
                <Select value={collectionId} onValueChange={setCollectionId}>
                  <SelectTrigger size="sm" className="w-56" aria-labelledby="collection-label">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value={ALL}>Semua dokumen</SelectItem>
                    {collections.data.map((c) => (
                      <SelectItem key={c.id} value={c.id}>
                        {c.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            ) : null}
            <ChatComposer
              streaming={chat.streaming}
              disabled={Boolean(chat.loadError)}
              onSend={(q) => chat.send(q, collectionId === ALL ? undefined : collectionId)}
              onStop={chat.stop}
            />
          </div>
        </div>
      </section>

      <aside
        aria-label="Sumber jawaban"
        className="hidden w-80 shrink-0 flex-col gap-3 overflow-y-auto border-l bg-card/60 p-4 xl:flex"
      >
        <h2 className="text-sm font-semibold">Sumber</h2>
        {sources}
      </aside>

      <Sheet open={historyOpen} onOpenChange={setHistoryOpen}>
        <SheetContent side="left" className="w-72 p-3 pt-10">
          <SheetTitle className="sr-only">Riwayat percakapan</SheetTitle>
          {history}
        </SheetContent>
      </Sheet>
      <Sheet open={sourcesOpen} onOpenChange={setSourcesOpen}>
        <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-md">
          <SheetHeader>
            <SheetTitle>Sumber</SheetTitle>
          </SheetHeader>
          <div className="px-4 pb-6">{sources}</div>
        </SheetContent>
      </Sheet>
    </div>
  );
}
