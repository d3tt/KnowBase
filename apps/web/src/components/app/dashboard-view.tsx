"use client";

import { useOrg } from "@/components/app/org-provider";
import { ApiStatus } from "@/components/system/api-status";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function DashboardView() {
  const { me, org } = useOrg();
  const firstName = me.user.full_name?.split(" ")[0];
  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">
          Selamat datang{firstName ? `, ${firstName}` : ""}
        </h1>
        <p className="text-muted-foreground">Workspace: {org.name}</p>
      </div>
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
