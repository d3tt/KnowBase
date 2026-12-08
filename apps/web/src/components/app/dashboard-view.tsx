"use client";

import { MailCheck } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { useOrg } from "@/components/app/org-provider";
import { ApiStatus } from "@/components/system/api-status";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { getPendingInvite } from "@/lib/invite";

export function DashboardView() {
  const { me, org } = useOrg();
  const firstName = me.user.full_name?.split(" ")[0];
  // Dirender hanya di browser (di dalam AppGate), aman membaca localStorage.
  const [pendingInvite] = useState(() => Boolean(getPendingInvite()));
  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">
          Selamat datang{firstName ? `, ${firstName}` : ""}
        </h1>
        <p className="text-muted-foreground">Workspace: {org.name}</p>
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
      <Card>
        <CardHeader>
          <CardTitle>Status sistem</CardTitle>
          <CardDescription>Koneksi ke backend KnowBase.</CardDescription>
        </CardHeader>
        <CardContent>
          <ApiStatus />
        </CardContent>
      </Card>
    </div>
  );
}
