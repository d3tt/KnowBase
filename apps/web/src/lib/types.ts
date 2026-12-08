export type Role = "owner" | "admin" | "member";

export type OrganizationSummary = {
  id: string;
  name: string;
  slug: string;
  role: Role;
};

export type MeResponse = {
  user: { id: string; email: string | null; full_name: string | null };
  organizations: OrganizationSummary[];
};

export type DocumentStatus = "pending" | "processing" | "ready" | "failed";

export type DocumentItem = {
  id: string;
  title: string;
  original_filename: string;
  collection_id: string;
  collection_name: string;
  status: DocumentStatus;
  error_message: string | null;
  page_count: number | null;
  size_bytes: number;
  uploaded_by_name: string | null;
  created_at: string;
  updated_at: string;
  processed_at: string | null;
};

export type DocumentList = { items: DocumentItem[]; total: number };

export type CollectionItem = {
  id: string;
  name: string;
  description: string | null;
  document_count: number;
  created_at: string;
};

export type Citation = {
  source_number: number;
  document_id: string | null;
  document_title: string;
  page_number: number;
  snippet: string;
  similarity: number | null;
};

export type MessageOutcome = "answered" | "insufficient" | "no_sources" | "error";

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  status: "complete" | "error";
  outcome: MessageOutcome | null;
  created_at: string;
  citations: Citation[];
};

export type Conversation = {
  id: string;
  title: string;
  collection_id: string | null;
  created_at: string;
  updated_at: string;
};

export type ConversationDetail = Conversation & { messages: ChatMessage[] };
