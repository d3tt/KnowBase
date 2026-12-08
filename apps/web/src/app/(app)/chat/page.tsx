import type { Metadata } from "next";
import { Suspense } from "react";

import { ChatView } from "@/components/chat/chat-view";

export const metadata: Metadata = { title: "Chat" };

export default function ChatPage() {
  // ChatView membaca ?c=<id percakapan> dengan useSearchParams, jadi perlu batas Suspense.
  return (
    <Suspense>
      <ChatView />
    </Suspense>
  );
}
