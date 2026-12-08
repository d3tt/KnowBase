"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuth } from "@/components/auth/auth-provider";
import { safeNextPath } from "@/lib/auth-schemas";

/** Halaman login/daftar: user yang sudah login langsung diarahkan ke tujuan (?next) / dashboard. */
export function RedirectIfSignedIn() {
  const { session } = useAuth();
  const router = useRouter();
  useEffect(() => {
    if (session) {
      router.replace(safeNextPath(new URLSearchParams(window.location.search).get("next")));
    }
  }, [session, router]);
  return null;
}
