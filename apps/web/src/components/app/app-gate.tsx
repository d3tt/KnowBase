"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";

import { AppShell } from "@/components/app/app-shell";
import { FullPageError, FullPageLoading } from "@/components/app/full-page-state";
import { OrgProvider } from "@/components/app/org-provider";
import { useAuth } from "@/components/auth/auth-provider";
import { useMe } from "@/hooks/use-me";
import { ApiError } from "@/lib/api-client";

/**
 * Penjaga halaman aplikasi: wajib login. Ini hanya untuk pengalaman pengguna;
 * keamanan data sebenarnya ditegakkan backend (setiap request diverifikasi).
 */
export function AppGate({ children }: { children: React.ReactNode }) {
  const { configured, loading, session, signOut } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const me = useMe();

  useEffect(() => {
    if (configured && !loading && !session) {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [configured, loading, session, router, pathname]);

  useEffect(() => {
    // Token ditolak backend (mis. dicabut): keluarkan user.
    if (me.error instanceof ApiError && me.error.status === 401) {
      void signOut().then(() => router.replace("/login"));
    }
  }, [me.error, signOut, router]);

  if (!configured) {
    return (
      <FullPageError
        title="Login belum dikonfigurasi"
        message="Isi NEXT_PUBLIC_SUPABASE_URL dan NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY di .env.local."
      />
    );
  }
  if (loading || !session || me.isPending) return <FullPageLoading />;
  if (me.error) {
    return (
      <FullPageError
        title="Gagal memuat akun"
        message={me.error instanceof ApiError ? me.error.message : "Terjadi kesalahan."}
        onRetry={() => me.refetch()}
      />
    );
  }
  if (me.data.organizations.length === 0) {
    return (
      <FullPageError
        title="Belum ada organisasi"
        message="Akun Anda belum tergabung ke organisasi mana pun. Hubungi admin organisasi Anda."
      />
    );
  }

  return (
    <OrgProvider me={me.data}>
      <AppShell>{children}</AppShell>
    </OrgProvider>
  );
}
