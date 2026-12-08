"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpenText, CircleAlert, Loader2, MailCheck } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useState } from "react";
import { browser } from "react-dom";

import { useAuth } from "@/components/auth/auth-provider";
import { ROLE_LABEL } from "@/components/members/members-view";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useApi } from "@/hooks/use-api";
import { ApiError } from "@/lib/api-client";
import { formatDateTime } from "@/lib/format";
import { clearPendingInvite, takeInviteTokenFromUrl } from "@/lib/invite";
import type { InvitationPreview } from "@/lib/types";

const ORG_KEY = "knowbase.currentOrgId";

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <main className="flex min-h-svh flex-col items-center justify-center gap-6 bg-muted/30 px-4 py-10">
      <Link href="/" className="flex items-center gap-2 font-semibold">
        <BookOpenText className="size-5" aria-hidden />
        KnowBase
      </Link>
      <Card className="w-full max-w-md">{children}</Card>
    </main>
  );
}

function Problem({ title, text }: { title: string; text: string }) {
  return (
    <Shell>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <CircleAlert className="size-5 text-destructive" aria-hidden />
          {title}
        </CardTitle>
        <CardDescription>{text}</CardDescription>
      </CardHeader>
      <CardFooter>
        <Button asChild variant="outline">
          <Link href="/dashboard">Ke dashboard</Link>
        </Button>
      </CardFooter>
    </Shell>
  );
}

export function InviteView() {
  use(browser("Token undangan dibaca dari hash URL / localStorage."));
  const { session, loading, signOut } = useAuth();
  const api = useApi();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [token] = useState(() => takeInviteTokenFromUrl());

  const preview = useQuery({
    queryKey: ["invitation", token, session?.user.id],
    queryFn: () =>
      api<InvitationPreview>("/invitations/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token }),
      }),
    enabled: Boolean(token && session),
  });

  const accept = useMutation({
    mutationFn: () =>
      api<{ organization_id: string }>("/invitations/accept", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token }),
      }),
    onSuccess: async ({ organization_id }) => {
      clearPendingInvite();
      window.localStorage.setItem(ORG_KEY, organization_id);
      await queryClient.invalidateQueries({ queryKey: ["me"] });
      router.replace("/dashboard");
    },
  });

  if (!token) {
    return (
      <Problem
        title="Tautan undangan tidak valid"
        text="Pastikan Anda membuka tautan lengkap yang dibagikan admin organisasi."
      />
    );
  }

  if (loading || (session && preview.isPending)) {
    return (
      <Shell>
        <CardContent className="flex items-center justify-center gap-2 py-10 text-muted-foreground">
          <Loader2 className="size-4 animate-spin" aria-hidden />
          Memeriksa undangan…
        </CardContent>
      </Shell>
    );
  }

  if (!session) {
    return (
      <Shell>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <MailCheck className="size-5" aria-hidden />
            Anda diundang ke KnowBase
          </CardTitle>
          <CardDescription>
            Masuk atau buat akun dengan <strong>email yang diundang</strong> untuk menerima
            undangan.
          </CardDescription>
        </CardHeader>
        <CardFooter className="flex gap-2">
          <Button asChild>
            <Link href="/login?next=/invite">Masuk</Link>
          </Button>
          <Button asChild variant="outline">
            <Link href="/signup?next=/invite">Daftar</Link>
          </Button>
        </CardFooter>
      </Shell>
    );
  }

  if (preview.isError) {
    clearPendingInvite();
    return (
      <Problem
        title="Undangan tidak ditemukan"
        text={
          preview.error instanceof ApiError
            ? preview.error.message
            : "Undangan tidak bisa diperiksa. Coba lagi nanti."
        }
      />
    );
  }

  const inv = preview.data;
  if (!inv) return null;

  if (inv.already_member) {
    clearPendingInvite();
    return (
      <Problem
        title="Anda sudah menjadi anggota"
        text={`Anda sudah tergabung di ${inv.organization_name}.`}
      />
    );
  }
  if (inv.status !== "valid") {
    clearPendingInvite();
    return (
      <Problem
        title={inv.status === "expired" ? "Undangan kedaluwarsa" : "Undangan sudah dipakai"}
        text="Minta admin organisasi untuk membuat undangan baru."
      />
    );
  }

  return (
    <Shell>
      <CardHeader>
        <CardTitle>Bergabung dengan {inv.organization_name}</CardTitle>
        <CardDescription>
          {inv.invited_by_name ? `${inv.invited_by_name} mengundang` : "Anda diundang"} sebagai{" "}
          <strong>{ROLE_LABEL[inv.role]}</strong>. Berlaku sampai {formatDateTime(inv.expires_at)}.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3 text-sm">
        {inv.email_matches ? (
          <p>
            Undangan untuk <strong>{inv.email}</strong>.
          </p>
        ) : (
          <p role="alert" className="text-destructive">
            Undangan ini untuk <strong>{inv.email}</strong>, sedangkan Anda masuk dengan{" "}
            <strong>{session.user.email}</strong>. Keluar lalu masuk dengan email yang diundang.
          </p>
        )}
        {accept.error ? (
          <p role="alert" className="text-destructive">
            {accept.error instanceof ApiError ? accept.error.message : "Gagal menerima undangan."}
          </p>
        ) : null}
      </CardContent>
      <CardFooter className="flex gap-2">
        {inv.email_matches ? (
          <Button onClick={() => accept.mutate()} disabled={accept.isPending}>
            {accept.isPending ? "Memproses…" : "Terima undangan"}
          </Button>
        ) : (
          <Button onClick={() => void signOut().then(() => router.replace("/login?next=/invite"))}>
            Keluar & ganti akun
          </Button>
        )}
        <Button asChild variant="ghost">
          <Link href="/dashboard">Nanti saja</Link>
        </Button>
      </CardFooter>
    </Shell>
  );
}
