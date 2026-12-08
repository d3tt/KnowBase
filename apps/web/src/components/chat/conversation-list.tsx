"use client";

import { MessageSquare, MoreHorizontal, Pencil, Plus, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useConversations,
  useDeleteConversation,
  useRenameConversation,
} from "@/hooks/use-conversations";
import { formatDateTime } from "@/lib/format";
import type { Conversation } from "@/lib/types";
import { cn } from "@/lib/utils";

type Props = {
  orgId: string;
  activeId: string | null;
  onSelect: (id: string | null) => void;
};

export function ConversationList({ orgId, activeId, onSelect }: Props) {
  const conversations = useConversations(orgId);
  const rename = useRenameConversation(orgId);
  const remove = useDeleteConversation(orgId);
  const [renaming, setRenaming] = useState<Conversation | null>(null);
  const [title, setTitle] = useState("");
  const [deleting, setDeleting] = useState<Conversation | null>(null);

  function submitRename(event: FormEvent) {
    event.preventDefault();
    if (!renaming || !title.trim()) return;
    rename.mutate({ id: renaming.id, title: title.trim() }, { onSuccess: () => setRenaming(null) });
  }

  return (
    <div className="flex h-full min-h-0 flex-col gap-3">
      <Button onClick={() => onSelect(null)} className="w-full justify-start">
        <Plus aria-hidden />
        Percakapan baru
      </Button>
      <h2 className="px-1 text-xs font-medium tracking-wide text-muted-foreground uppercase">
        Riwayat
      </h2>
      <div className="-mx-1 min-h-0 flex-1 overflow-y-auto px-1">
        {conversations.isPending ? (
          <div className="flex flex-col gap-2" aria-label="Memuat riwayat">
            {[0, 1, 2].map((i) => (
              <Skeleton key={i} className="h-9 w-full" />
            ))}
          </div>
        ) : conversations.isError ? (
          <p className="px-1 text-sm text-destructive">Gagal memuat riwayat.</p>
        ) : conversations.data.length === 0 ? (
          <p className="px-1 text-sm text-muted-foreground">Belum ada percakapan.</p>
        ) : (
          <ul className="flex flex-col gap-0.5">
            {conversations.data.map((c) => (
              <li key={c.id} className="group relative">
                <button
                  type="button"
                  onClick={() => onSelect(c.id)}
                  aria-current={c.id === activeId ? "page" : undefined}
                  title={`${c.title} · ${formatDateTime(c.updated_at)}`}
                  className={cn(
                    "flex w-full items-center gap-2 rounded-md py-2 pr-9 pl-2 text-left text-sm transition-colors hover:bg-accent",
                    c.id === activeId && "bg-accent font-medium",
                  )}
                >
                  <MessageSquare className="size-4 shrink-0 text-muted-foreground" aria-hidden />
                  <span className="truncate">{c.title}</span>
                </button>
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="absolute top-1/2 right-1 size-7 -translate-y-1/2 opacity-100 data-[state=open]:opacity-100 md:opacity-0 md:group-focus-within:opacity-100 md:group-hover:opacity-100"
                      aria-label={`Opsi percakapan ${c.title}`}
                    >
                      <MoreHorizontal />
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="end">
                    <DropdownMenuItem
                      onSelect={() => {
                        setTitle(c.title);
                        setRenaming(c);
                      }}
                    >
                      <Pencil aria-hidden />
                      Ganti judul
                    </DropdownMenuItem>
                    <DropdownMenuItem variant="destructive" onSelect={() => setDeleting(c)}>
                      <Trash2 aria-hidden />
                      Hapus
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
              </li>
            ))}
          </ul>
        )}
      </div>

      <Dialog open={renaming !== null} onOpenChange={(open) => !open && setRenaming(null)}>
        <DialogContent>
          <form onSubmit={submitRename} className="flex flex-col gap-4">
            <DialogHeader>
              <DialogTitle>Ganti judul percakapan</DialogTitle>
            </DialogHeader>
            <label htmlFor="conversation-title" className="sr-only">
              Judul
            </label>
            <Input
              id="conversation-title"
              value={title}
              maxLength={200}
              onChange={(e) => setTitle(e.target.value)}
              autoFocus
            />
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setRenaming(null)}>
                Batal
              </Button>
              <Button type="submit" disabled={!title.trim() || rename.isPending}>
                Simpan
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      <AlertDialog open={deleting !== null} onOpenChange={(open) => !open && setDeleting(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Hapus percakapan?</AlertDialogTitle>
            <AlertDialogDescription>
              &ldquo;{deleting?.title}&rdquo; beserta semua pesannya akan dihapus permanen.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Batal</AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-white hover:bg-destructive/90"
              onClick={() => {
                if (!deleting) return;
                const id = deleting.id;
                remove.mutate(id, { onSuccess: () => id === activeId && onSelect(null) });
              }}
            >
              Hapus
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
