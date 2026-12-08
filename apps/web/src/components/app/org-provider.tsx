"use client";

import { createContext, useContext, useMemo, useState } from "react";

import type { MeResponse, OrganizationSummary } from "@/lib/types";

type OrgState = {
  me: MeResponse;
  org: OrganizationSummary;
  setOrgId: (id: string) => void;
};

const OrgContext = createContext<OrgState | null>(null);
const STORAGE_KEY = "knowbase.currentOrgId";

/** Menyimpan organisasi yang sedang aktif (MVP: biasanya hanya satu). */
export function OrgProvider({ me, children }: { me: MeResponse; children: React.ReactNode }) {
  // Komponen ini hanya dirender di browser (setelah sesi login terbaca), jadi aman membaca localStorage.
  const [orgId, setOrgId] = useState<string | null>(() =>
    typeof window === "undefined" ? null : window.localStorage.getItem(STORAGE_KEY),
  );

  const org = me.organizations.find((o) => o.id === orgId) ?? me.organizations[0];

  const value = useMemo(
    () => ({
      me,
      org,
      setOrgId: (id: string) => {
        window.localStorage.setItem(STORAGE_KEY, id);
        setOrgId(id);
      },
    }),
    [me, org],
  );

  return <OrgContext.Provider value={value}>{children}</OrgContext.Provider>;
}

export function useOrg(): OrgState {
  const ctx = useContext(OrgContext);
  if (!ctx) throw new Error("useOrg harus dipakai di dalam <OrgProvider>.");
  return ctx;
}

export function canManage(role: string): boolean {
  return role === "owner" || role === "admin";
}
