"use client";

import {
  AlertTriangle,
  FileText,
  FolderOpen,
  MailCheck,
  MessageSquare,
  Upload,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { canManage, useOrg } from "@/components/app/org-provider";
import { MAX_UPLOAD_MB } from "@/components/documents/upload-dialog";
import { ApiStatus } from "@/components/system/api-status";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useConversations } from "@/hooks/use-conversations";
import { useCollections, useDocuments } from "@/hooks/use-documents";
import { formatDateTime } from "@/lib/format";
import { getPendingInvite } from "@/lib/invite";

function StatCard({
  label,
  value,
  hint,
  icon: Icon,
  href,
}: {
  label: string;
  value: number | undefined;
  hint?: string;
  icon: LucideIcon;
  href: string;
}) {
  return (
    <Link
      href={href}
      className="rounded-xl outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50"
    >
      <Card className="h-full transition-colors hover:bg-muted/40">
        <CardContent className="flex items-start justify-between gap-3">
          <div className="flex flex-col gap-1">
            <span className="text-sm text-muted-foreground">{label}</span>
            {value === undefined ? (
              <Skeleton className="h-8 w-12" />
            ) : (
              <span className="text-3xl font-bold tracking-tight tabular-nums">{value}</span>
            )}
            {hint ? <span className="text-xs text-muted-foreground">{hint}</span> : null}
          </div>
          <span className="flex size-9 items-center justify-center rounded-md bg-secondary text-primary">
            <Icon className="size-4.5" aria-hidden />
          </span>
        </CardContent>
      </Card>
    </Link>
  );
}

const START_STEPS = [
  {
    title: "Unggah PDF pertama",
    text: `Kebijakan, SOP, atau buku panduan, maksimal ${MAX_UPLOAD_MB} MB per file.`,
  },
  {
    title: "Tunggu status Siap",
    text: "KnowBase membaca dan mengindeks setiap halaman, biasanya kurang dari satu menit.",
  },
  {
    title: "Tanya di Chat",
    text: "Klik nomor sumber pada jawaban untuk melihat kutipan dan halamannya.",
  },
];

function GettingStarted({ manage }: { manage: boolean }) {
  return (
    <section
      aria-labelledby="mulai"
      className="flex flex-col gap-5 rounded-xl border border-mark bg-mark-soft/60 p-6"
    >
      <div className="flex flex-col gap-1">
        <h2 id="mulai" className="text-lg font-bold">
          Mulai dalam tiga langkah
        </h2>
        <p className="text-sm text-muted-foreground">
          {manage
            ? "Workspace ini belum punya dokumen."
            : "Workspace ini belum punya dokumen. Minta admin organisasi Anda mengunggahnya."}
        </p>
      </div>
      <ol className="grid gap-4 sm:grid-cols-3">
        {START_STEPS.map((step, i) => (
          <li key={step.title} className="flex gap-3">
            <span
              aria-hidden
              className="flex size-7 shrink-0 items-center justify-center rounded-full bg-ink text-sm font-bold text-ink-foreground"
            >
              {i + 1}
            </span>
            <div className="flex flex-col gap-0.5">
              <h3 className="text-sm font-semibold">{step.title}</h3>
              <p className="text-sm text-muted-foreground">{step.text}</p>
            </div>
          </li>
        ))}
      </ol>
      {manage ? (
        <Button asChild className="self-start">
          <Link href="/documents">
            <Upload aria-hidden />
            Unggah PDF
          </Link>
        </Button>
      ) : null}
    </section>
  );
}

export function DashboardView() {
  const { me, org } = useOrg();
  const firstName = me.user.full_name?.split(" ")[0];
  // Dirender hanya di browser (di dalam AppGate), aman membaca localStorage.
  const [pendingInvite] = useState(() => Boolean(getPendingInvite()));
  const documents = useDocuments(org.id, {});
  const collections = useCollections(org.id);
  const conversations = useConversations(org.id);

  const docs = documents.data?.items;
  const ready = docs?.filter((d) => d.status === "ready").length;
  const inProgress = docs?.filter(
    (d) => d.status === "pending" || d.status === "processing",
  ).length;
  const failed = docs?.filter((d) => d.status === "failed").length ?? 0;
  const recent = conversations.data?.slice(0, 5);
  const manage = canManage(org.role);

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-ink dark:text-foreground">
            Selamat datang{firstName ? `, ${firstName}` : ""}
          </h1>
          <p className="text-muted-foreground">Workspace: {org.name}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {manage ? (
            <Button asChild variant="outline">
              <Link href="/documents">
                <Upload aria-hidden />
                Unggah dokumen
              </Link>
            </Button>
          ) : null}
          <Button asChild>
            <Link href="/chat">
              <MessageSquare aria-hidden />
              Tanya dokumen
            </Link>
          </Button>
        </div>
      </div>

      {pendingInvite ? (
        <Alert>
          <MailCheck aria-hidden />
          <AlertTitle>Anda punya undangan yang belum diterima</AlertTitle>
          <AlertDescription>
            <Link href="/invite" className="underline underline-offset-4">
              Lihat undangan
            </Link>
          </AlertDescription>
        </Alert>
      ) : null}

      {failed > 0 ? (
        <Alert variant="destructive">
          <AlertTriangle aria-hidden />
          <AlertTitle>{failed} dokumen gagal diproses</AlertTitle>
          <AlertDescription>
            <Link href="/documents?status=failed" className="underline underline-offset-4">
              Lihat dokumen yang gagal
            </Link>
          </AlertDescription>
        </Alert>
      ) : null}

      {docs !== undefined && docs.length === 0 ? <GettingStarted manage={manage} /> : null}

      <section aria-label="Ringkasan" className="grid gap-4 sm:grid-cols-3">
        <StatCard
          label="Dokumen siap dicari"
          value={ready}
          hint={inProgress ? `${inProgress} sedang diproses` : undefined}
          icon={FileText}
          href="/documents"
        />
        <StatCard
          label="Koleksi"
          value={collections.data?.length}
          icon={FolderOpen}
          href="/collections"
        />
        <StatCard
          label="Percakapan Anda"
          value={conversations.data?.length}
          icon={MessageSquare}
          href="/chat"
        />
      </section>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>
              <h2>Percakapan terakhir</h2>
            </CardTitle>
            <CardDescription>Lanjutkan pertanyaan sebelumnya.</CardDescription>
          </CardHeader>
          <CardContent>
            {recent === undefined ? (
              <div className="flex flex-col gap-2">
                <Skeleton className="h-6 w-full" />
                <Skeleton className="h-6 w-2/3" />
              </div>
            ) : recent.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                Belum ada percakapan.{" "}
                <Link href="/chat" className="underline underline-offset-4">
                  Ajukan pertanyaan pertama
                </Link>
                .
              </p>
            ) : (
              <ul className="flex flex-col divide-y">
                {recent.map((c) => (
                  <li key={c.id}>
                    <Link
                      href={`/chat?c=${c.id}`}
                      className="flex items-center justify-between gap-3 py-2 text-sm hover:underline"
                    >
                      <span className="truncate">{c.title}</span>
                      <span className="shrink-0 text-xs text-muted-foreground">
                        {formatDateTime(c.updated_at)}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>
              <h2>Status sistem</h2>
            </CardTitle>
            <CardDescription>Koneksi ke backend KnowBase.</CardDescription>
          </CardHeader>
          <CardContent>
            <ApiStatus />
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
