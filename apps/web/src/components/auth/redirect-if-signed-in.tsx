"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { useAuth } from "@/components/auth/auth-provider";

/** Halaman login/daftar: user yang sudah login langsung diarahkan ke dashboard. */
export function RedirectIfSignedIn() {
  const { session } = useAuth();
  const router = useRouter();
  useEffect(() => {
    if (session) router.replace("/dashboard");
  }, [session, router]);
  return null;
}
