"use client";

import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useCollections } from "@/hooks/use-documents";
import { useUpdateDocument } from "@/hooks/use-manage";
import { ApiError } from "@/lib/api-client";
import type { DocumentItem } from "@/lib/types";

export function EditDocumentDialog({
  orgId,
  document,
  onClose,
}: {
  orgId: string;
  document: DocumentItem;
  onClose: () => void;
}) {
  const collections = useCollections(orgId);
  const update = useUpdateDocument(orgId);
  const [title, setTitle] = useState(document.title);
  const [collectionId, setCollectionId] = useState(document.collection_id);

  function submit(event: FormEvent) {
    event.preventDefault();
    const changes: { title?: string; collection_id?: string } = {};
    if (title.trim() && title.trim() !== document.title) changes.title = title.trim();
    if (collectionId !== document.collection_id) changes.collection_id = collectionId;
    if (!Object.keys(changes).length) return onClose();
    update.mutate({ id: document.id, ...changes }, { onSuccess: onClose });
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <form onSubmit={submit} className="flex flex-col gap-4">
          <DialogHeader>
            <DialogTitle>Ubah dokumen</DialogTitle>
            <DialogDescription>Ganti judul atau pindahkan ke koleksi lain.</DialogDescription>
          </DialogHeader>
          <div className="flex flex-col gap-2">
            <Label htmlFor="document-title">Judul</Label>
            <Input
              id="document-title"
              value={title}
              maxLength={255}
              onChange={(e) => setTitle(e.target.value)}
              required
            />
          </div>
          <div className="flex flex-col gap-2">
            <Label id="document-collection-label">Koleksi</Label>
            <Select value={collectionId} onValueChange={setCollectionId}>
              <SelectTrigger className="w-full" aria-labelledby="document-collection-label">
                <SelectValue placeholder="Memuat koleksi…" />
              </SelectTrigger>
              <SelectContent>
                {collections.data?.map((c) => (
                  <SelectItem key={c.id} value={c.id}>
                    {c.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          {update.error ? (
            <p role="alert" className="text-sm text-destructive">
              {update.error instanceof ApiError ? update.error.message : "Gagal menyimpan."}
            </p>
          ) : null}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>
              Batal
            </Button>
            <Button type="submit" disabled={!title.trim() || update.isPending}>
              {update.isPending ? "Menyimpan…" : "Simpan"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
