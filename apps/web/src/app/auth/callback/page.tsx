"use client";

import { LoaderCircle } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { useAuth } from "@/components/auth/auth-provider";
import { getPendingInvite } from "@/lib/invite";

/**
 * Tujuan tautan konfirmasi email. supabase-js otomatis menukar kode di URL menjadi sesi
 * (detectSessionInUrl), lalu kita arahkan user ke dashboard.
 */
export default function AuthCallbackPage() {
  const { session, loading } = useAuth();
  const router = useRouter();
  const [timedOut, setTimedOut] = useState(false);

  useEffect(() => {
    // Jika user mendaftar dari tautan undangan, lanjutkan ke halaman undangan.
    if (session) router.replace(getPendingInvite() ? "/invite" : "/dashboard");
  }, [session, router]);

  useEffect(() => {
    const t = setTimeout(() => setTimedOut(true), 8000);
    return () => clearTimeout(t);
  }, []);

  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-3 px-6 text-center">
      {!timedOut || loading ? (
        <p role="status" className="flex items-center gap-2 text-muted-foreground">
          <LoaderCircle className="size-4 animate-spin" aria-hidden />
          Memverifikasi akun Anda…
        </p>
      ) : (
        <>
          <p className="font-medium">Tautan tidak valid atau sudah kedaluwarsa.</p>
          <Link href="/login" className="text-sm underline underline-offset-4">
            Kembali ke halaman masuk
          </Link>
        </>
      )}
    </main>
  );
}
