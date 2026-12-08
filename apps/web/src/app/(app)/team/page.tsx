import type { Metadata } from "next";

import { MembersView } from "@/components/members/members-view";

export const metadata: Metadata = { title: "Tim" };

export default function TeamPage() {
  return <MembersView />;
}
