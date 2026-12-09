"use client";

import {
  ExternalLink,
  FileText,
  MoreHorizontal,
  Pencil,
  RotateCcw,
  Search,
  Trash2,
} from "lucide-react";
import { useDeferredValue, useState } from "react";

import { FullPageError } from "@/components/app/full-page-state";
import { canManage, useOrg } from "@/components/app/org-provider";
import { EditDocumentDialog } from "@/components/documents/edit-document-dialog";
import { STATUS_LABEL, StatusBadge } from "@/components/documents/status-badge";
import { UploadDialog } from "@/components/documents/upload-dialog";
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
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import {
  useCollections,
  useDeleteDocument,
  useDocuments,
  useOpenDocument,
  useReprocessDocument,
} from "@/hooks/use-documents";
import { ApiError } from "@/lib/api-client";
import { formatBytes, formatDateTime } from "@/lib/format";
import { openInNewTab } from "@/lib/open-tab";
import type { DocumentItem, DocumentStatus } from "@/lib/types";

const ALL = "all";

export function DocumentsView() {
  const { org } = useOrg();
  const manage = canManage(org.role);
  const [search, setSearch] = useState("");
  // Bisa dibuka dari Dashboard dengan ?status=failed.
  const [status, setStatus] = useState<string>(() => {
    const raw = new URLSearchParams(window.location.search).get("status");
    return raw && Object.hasOwn(STATUS_LABEL, raw) ? raw : ALL;
  });
  // Bisa dibuka dari halaman Koleksi dengan ?collection=<id>.
  const [collectionId, setCollectionId] = useState<string>(
    () => new URLSearchParams(window.location.search).get("collection") ?? ALL,
  );
  const deferredSearch = useDeferredValue(search.trim());
  const [toDelete, setToDelete] = useState<DocumentItem | null>(null);
  const [toEdit, setToEdit] = useState<DocumentItem | null>(null);

  const collections = useCollections(org.id);
  const documents = useDocuments(org.id, {
    q: deferredSearch || undefined,
    status: status === ALL ? undefined : (status as DocumentStatus),
    collectionId: collectionId === ALL ? undefined : collectionId,
  });
  const remove = useDeleteDocument(org.id);
  const reprocess = useReprocessDocument(org.id);
  const openDoc = useOpenDocument(org.id);
  const filtered = Boolean(deferredSearch) || status !== ALL || collectionId !== ALL;

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-ink dark:text-foreground">
            Dokumen
          </h1>
          <p className="text-muted-foreground">
            Sumber pengetahuan organisasi. Hanya dokumen berstatus “Siap” yang dipakai untuk
            menjawab.
          </p>
        </div>
        {manage ? <UploadDialog orgId={org.id} /> : null}
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="relative min-w-56 flex-1">
          <Search
            className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
            aria-hidden
          />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Cari judul atau nama file…"
            aria-label="Cari dokumen"
            className="pl-9"
          />
        </div>
        <Select value={collectionId} onValueChange={setCollectionId}>
          <SelectTrigger className="w-48" aria-label="Filter koleksi">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>Semua koleksi</SelectItem>
            {collections.data?.map((c) => (
              <SelectItem key={c.id} value={c.id}>
                {c.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select value={status} onValueChange={setStatus}>
          <SelectTrigger className="w-40" aria-label="Filter status">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>Semua status</SelectItem>
            {(Object.keys(STATUS_LABEL) as DocumentStatus[]).map((s) => (
              <SelectItem key={s} value={s}>
                {STATUS_LABEL[s]}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {documents.error ? (
        <FullPageError
          title="Gagal memuat dokumen"
          message={
            documents.error instanceof ApiError ? documents.error.message : "Terjadi kesalahan."
          }
          onRetry={() => documents.refetch()}
        />
      ) : documents.isPending ? (
        <div className="flex flex-col gap-2" aria-label="Memuat dokumen" role="status">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-12 w-full" />
          ))}
        </div>
      ) : documents.data.items.length === 0 ? (
        <EmptyState filtered={filtered} manage={manage} />
      ) : (
        <div className="rounded-lg border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Dokumen</TableHead>
                <TableHead className="hidden md:table-cell">Koleksi</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="hidden text-right sm:table-cell">Halaman</TableHead>
                <TableHead className="hidden text-right lg:table-cell">Ukuran</TableHead>
                <TableHead className="hidden lg:table-cell">Diunggah</TableHead>
                <TableHead className="w-12">
                  <span className="sr-only">Aksi</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {documents.data.items.map((doc) => (
                <TableRow key={doc.id}>
                  <TableCell className="max-w-72">
                    <div className="flex items-start gap-2">
                      <FileText
                        className="mt-0.5 size-4 shrink-0 text-muted-foreground"
                        aria-hidden
                      />
                      <div className="min-w-0">
                        <p className="truncate font-medium" title={doc.title}>
                          {doc.title}
                        </p>
                        <p
                          className="truncate text-xs text-muted-foreground"
                          title={doc.original_filename}
                        >
                          {doc.original_filename}
                        </p>
                      </div>
                    </div>
                  </TableCell>
                  <TableCell className="hidden md:table-cell">{doc.collection_name}</TableCell>
                  <TableCell>
                    {doc.status === "failed" && doc.error_message ? (
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <span tabIndex={0}>
                            <StatusBadge status={doc.status} />
                          </span>
                        </TooltipTrigger>
                        <TooltipContent className="max-w-xs">{doc.error_message}</TooltipContent>
                      </Tooltip>
                    ) : (
                      <StatusBadge status={doc.status} />
                    )}
                  </TableCell>
                  <TableCell className="hidden text-right tabular-nums sm:table-cell">
                    {doc.page_count ?? "–"}
                  </TableCell>
                  <TableCell className="hidden text-right tabular-nums lg:table-cell">
                    {formatBytes(doc.size_bytes)}
                  </TableCell>
                  <TableCell className="hidden text-sm text-muted-foreground lg:table-cell">
                    <div>{formatDateTime(doc.created_at)}</div>
                    {doc.uploaded_by_name ? (
                      <div className="text-xs">{doc.uploaded_by_name}</div>
                    ) : null}
                  </TableCell>
                  <TableCell>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" aria-label={`Aksi untuk ${doc.title}`}>
                          <MoreHorizontal />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem
                          onSelect={() =>
                            openInNewTab(() => openDoc.mutateAsync({ documentId: doc.id }))
                          }
                        >
                          <ExternalLink aria-hidden />
                          Buka PDF
                        </DropdownMenuItem>
                        {manage ? (
                          <DropdownMenuItem onSelect={() => setToEdit(doc)}>
                            <Pencil aria-hidden />
                            Ubah judul / koleksi
                          </DropdownMenuItem>
                        ) : null}
                        {manage && (doc.status === "failed" || doc.status === "ready") ? (
                          <DropdownMenuItem onSelect={() => reprocess.mutate(doc.id)}>
                            <RotateCcw aria-hidden />
                            Proses ulang
                          </DropdownMenuItem>
                        ) : null}
                        {manage ? (
                          <>
                            <DropdownMenuSeparator />
                            <DropdownMenuItem
                              variant="destructive"
                              onSelect={() => setToDelete(doc)}
                            >
                              <Trash2 aria-hidden />
                              Hapus
                            </DropdownMenuItem>
                          </>
                        ) : null}
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      {toEdit ? (
        <EditDocumentDialog orgId={org.id} document={toEdit} onClose={() => setToEdit(null)} />
      ) : null}

      <AlertDialog open={Boolean(toDelete)} onOpenChange={(open) => !open && setToDelete(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Hapus dokumen?</AlertDialogTitle>
            <AlertDialogDescription>
              “{toDelete?.title}” beserta seluruh potongan teksnya akan dihapus permanen dan tidak
              lagi dipakai untuk menjawab pertanyaan.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Batal</AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-white hover:bg-destructive/90"
              onClick={() => {
                if (toDelete) remove.mutate(toDelete.id);
                setToDelete(null);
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

function EmptyState({ filtered, manage }: { filtered: boolean; manage: boolean }) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-lg border border-dashed px-6 py-16 text-center">
      <FileText className="size-8 text-muted-foreground" aria-hidden />
      <h2 className="font-medium">
        {filtered ? "Tidak ada dokumen yang cocok" : "Belum ada dokumen"}
      </h2>
      <p className="max-w-sm text-sm text-muted-foreground">
        {filtered
          ? "Ubah kata kunci atau filter pencarian."
          : manage
            ? "Unggah PDF pertama Anda, misalnya handbook karyawan atau SOP."
            : "Admin organisasi belum mengunggah dokumen."}
      </p>
    </div>
  );
}
