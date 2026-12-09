"use client";

import { FolderOpen, MoreHorizontal, Pencil, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { useState, type FormEvent } from "react";

import { FullPageError } from "@/components/app/full-page-state";
import { canManage, useOrg } from "@/components/app/org-provider";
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
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { useCollections } from "@/hooks/use-documents";
import { useCollectionMutations } from "@/hooks/use-manage";
import { ApiError } from "@/lib/api-client";
import type { CollectionItem } from "@/lib/types";

type Editing = { mode: "create" } | { mode: "edit"; collection: CollectionItem };

function errorText(error: unknown): string | null {
  if (!error) return null;
  return error instanceof ApiError ? error.message : "Terjadi kesalahan. Coba lagi.";
}

function CollectionDialog({
  orgId,
  editing,
  onClose,
}: {
  orgId: string;
  editing: Editing;
  onClose: () => void;
}) {
  const { create, update } = useCollectionMutations(orgId);
  const initial = editing.mode === "edit" ? editing.collection : null;
  const [name, setName] = useState(initial?.name ?? "");
  const [description, setDescription] = useState(initial?.description ?? "");
  const mutation = editing.mode === "create" ? create : update;

  function submit(event: FormEvent) {
    event.preventDefault();
    const payload = { name: name.trim(), description: description.trim() || null };
    if (!payload.name) return;
    if (editing.mode === "create") create.mutate(payload, { onSuccess: onClose });
    else update.mutate({ id: editing.collection.id, ...payload }, { onSuccess: onClose });
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <form onSubmit={submit} className="flex flex-col gap-4">
          <DialogHeader>
            <DialogTitle>{editing.mode === "create" ? "Koleksi baru" : "Ubah koleksi"}</DialogTitle>
            <DialogDescription>
              Kelompokkan dokumen per topik (mis. HR, IT, Keuangan). Chat bisa dibatasi ke satu
              koleksi.
            </DialogDescription>
          </DialogHeader>
          <div className="flex flex-col gap-2">
            <Label htmlFor="collection-name">Nama</Label>
            <Input
              id="collection-name"
              value={name}
              maxLength={120}
              onChange={(e) => setName(e.target.value)}
              autoFocus
              required
            />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="collection-description">Deskripsi (opsional)</Label>
            <Textarea
              id="collection-description"
              value={description}
              maxLength={1000}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>
          {mutation.error ? (
            <p role="alert" className="text-sm text-destructive">
              {errorText(mutation.error)}
            </p>
          ) : null}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              Batal
            </Button>
            <Button type="submit" disabled={!name.trim() || mutation.isPending}>
              {mutation.isPending ? "Menyimpan…" : "Simpan"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function CollectionsView() {
  const { org } = useOrg();
  const manage = canManage(org.role);
  const collections = useCollections(org.id);
  const { remove } = useCollectionMutations(org.id);
  const [editing, setEditing] = useState<Editing | null>(null);
  const [deleting, setDeleting] = useState<CollectionItem | null>(null);
  const deleteError = errorText(remove.error);

  if (collections.isError) {
    return (
      <FullPageError
        title="Gagal memuat koleksi"
        message={errorText(collections.error) ?? "Terjadi kesalahan."}
        onRetry={() => void collections.refetch()}
      />
    );
  }

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-ink dark:text-foreground">
            Koleksi
          </h1>
          <p className="text-muted-foreground">Kategori untuk mengelompokkan dokumen.</p>
        </div>
        {manage ? (
          <Button onClick={() => setEditing({ mode: "create" })}>
            <Plus aria-hidden />
            Koleksi baru
          </Button>
        ) : null}
      </div>

      {deleteError ? (
        <Alert variant="destructive" role="alert">
          <AlertDescription>{deleteError}</AlertDescription>
        </Alert>
      ) : null}

      {collections.isPending ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-32" />
          ))}
        </div>
      ) : (
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {collections.data.map((c) => (
            <li key={c.id}>
              <Card className="h-full gap-3">
                <CardHeader className="flex flex-row items-start justify-between gap-2">
                  <div className="flex min-w-0 flex-col gap-1">
                    <CardTitle className="flex items-center gap-2 text-base">
                      <FolderOpen className="size-4 shrink-0 text-muted-foreground" aria-hidden />
                      <span className="truncate">{c.name}</span>
                    </CardTitle>
                    <CardDescription className="line-clamp-2">
                      {c.description ?? "Tanpa deskripsi"}
                    </CardDescription>
                  </div>
                  {manage ? (
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="size-8 shrink-0"
                          aria-label={`Opsi koleksi ${c.name}`}
                        >
                          <MoreHorizontal />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem
                          onSelect={() => setEditing({ mode: "edit", collection: c })}
                        >
                          <Pencil aria-hidden />
                          Ubah
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        <DropdownMenuItem
                          variant="destructive"
                          disabled={c.document_count > 0}
                          onSelect={() => {
                            remove.reset();
                            setDeleting(c);
                          }}
                        >
                          <Trash2 aria-hidden />
                          {c.document_count > 0 ? "Hapus (kosongkan dulu)" : "Hapus"}
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  ) : null}
                </CardHeader>
                <CardContent>
                  <Link
                    href={`/documents?collection=${c.id}`}
                    className="text-sm text-muted-foreground underline-offset-4 hover:underline"
                  >
                    {c.document_count} dokumen
                  </Link>
                </CardContent>
              </Card>
            </li>
          ))}
        </ul>
      )}

      {editing ? (
        <CollectionDialog orgId={org.id} editing={editing} onClose={() => setEditing(null)} />
      ) : null}

      <AlertDialog open={deleting !== null} onOpenChange={(open) => !open && setDeleting(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Hapus koleksi?</AlertDialogTitle>
            <AlertDialogDescription>
              Koleksi &ldquo;{deleting?.name}&rdquo; akan dihapus. Tindakan ini tidak bisa
              dibatalkan.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Batal</AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-white hover:bg-destructive/90"
              onClick={() => deleting && remove.mutate(deleting.id)}
            >
              Hapus
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
