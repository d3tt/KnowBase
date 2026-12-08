import type { ChatMessage } from "@/lib/types";

/** Teks untuk tombol "Salin": jawaban + daftar sumber agar tetap bisa ditelusuri di luar aplikasi. */
export function formatForClipboard(message: ChatMessage): string {
  if (!message.citations.length) return message.content;
  const sources = message.citations
    .map((c) => `[${c.source_number}] ${c.document_title}, hal. ${c.page_number}`)
    .join("\n");
  return `${message.content}\n\nSumber:\n${sources}`;
}

export const EXAMPLE_QUESTIONS = [
  "Berapa hari cuti tahunan untuk karyawan tetap?",
  "Bagaimana cara reset password akun kantor?",
  "Apa saja yang bisa diklaim sebagai reimbursement?",
];
