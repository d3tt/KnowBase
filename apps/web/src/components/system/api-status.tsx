"use client";

import { useQuery } from "@tanstack/react-query";
import { CircleCheck, CircleAlert, LoaderCircle, RefreshCw } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api-client";
import { fetchHealth } from "@/lib/health";

/** Menampilkan apakah backend FastAPI bisa dihubungi. */
export function ApiStatus({ compact = false }: { compact?: boolean }) {
  const { data, error, isPending, isFetching, refetch } = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    retry: false,
  });

  if (compact) {
    const state = isPending ? "pending" : error ? "error" : "ok";
    return (
      <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
        <span
          aria-hidden
          className={
            state === "ok"
              ? "size-2 rounded-full bg-success"
              : state === "error"
                ? "size-2 rounded-full bg-destructive"
                : "size-2 animate-pulse rounded-full bg-muted-foreground"
          }
        />
        {state === "ok"
          ? "Layanan berjalan normal"
          : state === "error"
            ? "Backend tidak dapat dihubungi"
            : "Memeriksa layanan…"}
        {state === "error" ? (
          <Button
            variant="link"
            size="sm"
            className="h-auto p-0"
            onClick={() => refetch()}
            disabled={isFetching}
          >
            Coba lagi
          </Button>
        ) : null}
      </p>
    );
  }

  if (isPending) {
    return (
      <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
        <LoaderCircle className="size-4 animate-spin" aria-hidden />
        Memeriksa koneksi ke backend…
      </p>
    );
  }

  if (error) {
    const message = error instanceof ApiError ? error.message : "Terjadi kesalahan tak terduga.";
    return (
      <div role="alert" className="flex flex-col gap-3">
        <p className="flex items-center gap-2 text-sm font-medium text-destructive">
          <CircleAlert className="size-4" aria-hidden />
          Backend tidak dapat dihubungi
        </p>
        <p className="text-sm text-muted-foreground">{message}</p>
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
      <CircleCheck className="size-4 text-success" aria-hidden />
      <span className="font-medium">Backend terhubung</span>
      <Badge variant="secondary">v{data.version}</Badge>
      <Badge variant="outline">{data.environment}</Badge>
    </div>
  );
}
