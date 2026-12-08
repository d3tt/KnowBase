import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { AnswerText, parseBlocks } from "@/components/chat/answer-text";
import { formatForClipboard } from "@/lib/chat-format";
import type { ChatMessage } from "@/lib/types";

describe("parseBlocks", () => {
  it("mengelompokkan paragraf dan daftar", () => {
    expect(parseBlocks("Intro\n\n- satu\n- dua\n1. a\n2) b\nPenutup")).toEqual([
      { kind: "p", lines: ["Intro"] },
      { kind: "ul", items: ["satu", "dua"] },
      { kind: "ol", items: ["a", "b"] },
      { kind: "p", lines: ["Penutup"] },
    ]);
  });
});

describe("AnswerText", () => {
  it("membuat penanda sitasi yang valid bisa diklik", () => {
    const onClick = vi.fn();
    render(
      <AnswerText
        text="Cuti **14 hari** [1]. Lainnya [3]."
        citationNumbers={[1]}
        onCitationClick={onClick}
      />,
    );
    expect(screen.getByText("14 hari").tagName).toBe("STRONG");
    fireEvent.click(screen.getByRole("button", { name: "Lihat sumber 1" }));
    expect(onClick).toHaveBeenCalledWith(1);
    // nomor yang tidak ada di daftar sitasi tidak bisa diklik
    expect(screen.queryByRole("button", { name: "Lihat sumber 3" })).toBeNull();
  });

  it("tidak pernah merender HTML dari jawaban", () => {
    const { container } = render(<AnswerText text={'<img src=x onerror="alert(1)">'} />);
    expect(container.querySelector("img")).toBeNull();
    expect(container.textContent).toContain("<img");
  });
});

describe("formatForClipboard", () => {
  it("menambahkan daftar sumber", () => {
    const message = {
      content: "Cuti 14 hari [1].",
      citations: [{ source_number: 1, document_title: "Kebijakan Cuti", page_number: 2 }],
    } as ChatMessage;
    expect(formatForClipboard(message)).toBe(
      "Cuti 14 hari [1].\n\nSumber:\n[1] Kebijakan Cuti, hal. 2",
    );
  });
});
