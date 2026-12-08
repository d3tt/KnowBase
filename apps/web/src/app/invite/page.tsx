import type { Metadata } from "next";
import { Suspense } from "react";

import { InviteView } from "@/components/invite/invite-view";

export const metadata: Metadata = { title: "Undangan", robots: { index: false } };

export default function InvitePage() {
  return (
    <Suspense
      fallback={<p className="py-24 text-center text-muted-foreground">Memuat undangan…</p>}
    >
      <InviteView />
    </Suspense>
  );
}
