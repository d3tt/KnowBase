"use client";

import { CircleAlert, FileUp, LoaderCircle, Upload } from "lucide-react";
import { useId, useRef, useState } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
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
import { useCollections, useUploadDocument } from "@/hooks/use-documents";
import { ApiError } from "@/lib/api-client";
import { formatBytes } from "@/lib/format";
import { cn } from "@/lib/utils";

// Batas ukuran mengikuti hosting backend (Vercel Functions: body maks ±4,5 MB). Harus sama dengan
// MAX_UPLOAD_MB di backend.
export const MAX_UPLOAD_MB = Number(process.env.NEXT_PUBLIC_MAX_UPLOAD_MB) || 20;
export const MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024;

/** Validasi cepat di browser. Backend tetap memvalidasi ulang (isi file, jumlah halaman, dll). */
export function validateFile(file: File): string | null {
  if (!file.name.toLowerCase().endsWith(".pdf")) return "Saat ini hanya file PDF yang didukung.";
  if (file.size === 0) return "File kosong.";
  if (file.size > MAX_UPLOAD_BYTES) return `Ukuran file melebihi batas ${MAX_UPLOAD_MB} MB.`;
  return null;
}

export function UploadDialog({ orgId }: { orgId: string }) {
  const [open, setOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [collectionId, setCollectionId] = useState<string | undefined>();
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const titleId = useId();
  const collections = useCollections(orgId);
  const upload = useUploadDocument(orgId);

  function pick(next: File | undefined) {
    if (!next) return;
    setFile(next);
    setFileError(validateFile(next));
    upload.reset();
  }

  function reset() {
    setFile(null);
    setFileError(null);
    setTitle("");
    upload.reset();
  }

  async function submit() {
    if (!file || fileError) return;
    try {
      await upload.mutateAsync({ file, collectionId, title: title.trim() || undefined });
      reset();
      setOpen(false);
    } catch {
      // pesan ditampilkan dari upload.error
    }
  }

  const serverError =
    upload.error instanceof ApiError ? upload.error.message : upload.error ? "Unggah gagal." : null;

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (!next) reset();
      }}
    >
      <DialogTrigger asChild>
        <Button>
          <Upload aria-hidden />
          Unggah dokumen
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Unggah dokumen</DialogTitle>
          <DialogDescription>
            PDF berisi teks, maksimal {MAX_UPLOAD_MB} MB. Dokumen akan diproses agar bisa ditanyakan
            di chat.
          </DialogDescription>
        </DialogHeader>

        <div className="flex flex-col gap-4">
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              pick(e.dataTransfer.files[0]);
            }}
            className={cn(
              "flex flex-col items-center gap-2 rounded-lg border-2 border-dashed p-6 text-center transition-colors hover:bg-muted/50 focus-visible:ring-[3px] focus-visible:ring-ring/50 focus-visible:outline-none",
              dragging && "border-primary bg-muted/50",
            )}
          >
            <FileUp className="size-8 text-muted-foreground" aria-hidden />
            {file ? (
              <span className="text-sm">
                <span className="font-medium">{file.name}</span>{" "}
                <span className="text-muted-foreground">({formatBytes(file.size)})</span>
              </span>
            ) : (
              <span className="text-sm text-muted-foreground">
                Seret file PDF ke sini, atau{" "}
                <span className="font-medium text-foreground">pilih file</span>
              </span>
            )}
          </button>
          <input
            ref={inputRef}
            type="file"
            accept="application/pdf,.pdf"
            className="sr-only"
            aria-label="Pilih file PDF"
            onChange={(e) => {
              pick(e.target.files?.[0]);
              e.target.value = "";
            }}
          />

          <div className="flex flex-col gap-2">
            <Label htmlFor={titleId}>Judul (opsional)</Label>
            <Input
              id={titleId}
              value={title}
              maxLength={255}
              placeholder="Default: nama file"
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>

          <div className="flex flex-col gap-2">
            <Label>Koleksi</Label>
            <Select
              value={collectionId ?? collections.data?.[0]?.id}
              onValueChange={setCollectionId}
              disabled={!collections.data?.length}
            >
              <SelectTrigger className="w-full" aria-label="Koleksi">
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

          {fileError || serverError ? (
            <Alert variant="destructive">
              <CircleAlert aria-hidden />
              <AlertDescription>{fileError ?? serverError}</AlertDescription>
            </Alert>
          ) : null}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)} disabled={upload.isPending}>
            Batal
          </Button>
          <Button onClick={submit} disabled={!file || Boolean(fileError) || upload.isPending}>
            {upload.isPending ? <LoaderCircle className="animate-spin" aria-hidden /> : null}
            {upload.isPending ? "Mengunggah…" : "Unggah"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
