"use client"; // Error boundary wajib Client Component

import { useEffect } from "react";

import { Button } from "@/components/ui/button";

export default function Error({ error, retry }: { error: unknown; retry: () => void }) {
  useEffect(() => {
    // Fase 9: kirim ke layanan monitoring. Untuk sekarang cukup console.
    console.error(error);
  }, [error]);

  return (
    <main className="mx-auto flex max-w-md flex-1 flex-col items-center justify-center gap-4 px-6 text-center">
      <h1 className="text-2xl font-semibold">Terjadi kesalahan</h1>
      <p className="text-muted-foreground">
        Halaman ini gagal dimuat. Silakan coba lagi. Jika masalah berlanjut, hubungi admin.
      </p>
      <Button onClick={() => retry()}>Coba lagi</Button>
    </main>
  );
}
