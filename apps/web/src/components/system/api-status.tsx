"use client";

import { useQuery } from "@tanstack/react-query";
import { CircleCheck, CircleAlert, LoaderCircle, RefreshCw } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api-client";
import { fetchHealth } from "@/lib/health";

/** Menampilkan apakah backend FastAPI bisa dihubungi. */
export function ApiStatus() {
  const { data, error, isPending, isFetching, refetch } = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    retry: false,
  });

  if (isPending) {
    return (
      <p role="status" className="text-muted-foreground flex items-center gap-2 text-sm">
        <LoaderCircle className="size-4 animate-spin" aria-hidden />
        Memeriksa koneksi ke backend…
      </p>
    );
  }

  if (error) {
    const message = error instanceof ApiError ? error.message : "Terjadi kesalahan tak terduga.";
    return (
      <div role="alert" className="flex flex-col gap-3">
        <p className="text-destructive flex items-center gap-2 text-sm font-medium">
          <CircleAlert className="size-4" aria-hidden />
          Backend tidak dapat dihubungi
        </p>
        <p className="text-muted-foreground text-sm">{message}</p>
        <Button
          variant="outline"
          size="sm"
          className="self-start"
          onClick={() => refetch()}
          disabled={isFetching}
        >
          <RefreshCw className={isFetching ? "animate-spin" : undefined} aria-hidden />
          Coba lagi
        </Button>
      </div>
    );
  }

  return (
    <div role="status" className="flex flex-wrap items-center gap-2 text-sm">
      <CircleCheck className="text-success size-4" aria-hidden />
      <span className="font-medium">Backend terhubung</span>
      <Badge variant="secondary">v{data.version}</Badge>
      <Badge variant="outline">{data.environment}</Badge>
    </div>
  );
}
