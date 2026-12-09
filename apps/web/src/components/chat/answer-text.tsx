"use client";

import { Fragment, type ReactNode } from "react";

import { cn } from "@/lib/utils";

/**
 * Menampilkan jawaban AI sebagai teks aman (tanpa HTML mentah): paragraf, daftar berpoin/bernomor,
 * **tebal**, dan penanda sitasi [n] yang bisa diklik untuk membuka sumbernya.
 */
type Props = {
  text: string;
  /** Nomor sumber yang valid; penanda lain ditampilkan sebagai teks biasa. */
  citationNumbers?: number[];
  activeCitation?: number | null;
  onCitationClick?: (n: number) => void;
};

type Block = { kind: "p"; lines: string[] } | { kind: "ul" | "ol"; items: string[] };

const BULLET = /^\s*[-*•]\s+/;
const NUMBERED = /^\s*\d+[.)]\s+/;

export function parseBlocks(text: string): Block[] {
  const blocks: Block[] = [];
  for (const raw of text.split("\n")) {
    const line = raw.trimEnd();
    if (!line.trim()) {
      blocks.push({ kind: "p", lines: [] });
      continue;
    }
    const kind = BULLET.test(line) ? "ul" : NUMBERED.test(line) ? "ol" : "p";
    const last = blocks.at(-1);
    if (kind === "p") {
      if (last?.kind === "p") last.lines.push(line);
      else blocks.push({ kind: "p", lines: [line] });
    } else {
      const item = line.replace(kind === "ul" ? BULLET : NUMBERED, "");
      if (last?.kind === kind) last.items.push(item);
      else blocks.push({ kind, items: [item] });
    }
  }
  return blocks.filter((b) => (b.kind === "p" ? b.lines.length > 0 : b.items.length > 0));
}

const INLINE = /(\*\*[^*]+\*\*|\[\d+\])/g;

export function AnswerText({ text, citationNumbers = [], activeCitation, onCitationClick }: Props) {
  const valid = new Set(citationNumbers);

  function inline(content: string, keyPrefix: string): ReactNode[] {
    return content.split(INLINE).map((part, i) => {
      const key = `${keyPrefix}-${i}`;
      if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
        return <strong key={key}>{part.slice(2, -2)}</strong>;
      }
      const cite = /^\[(\d+)\]$/.exec(part);
      if (cite) {
        const n = Number(cite[1]);
        if (!valid.has(n) || !onCitationClick) {
          return (
            <sup key={key} className="text-xs text-muted-foreground">
              [{n}]
            </sup>
          );
        }
        return (
          <button
            key={key}
            type="button"
            onClick={() => onCitationClick(n)}
            aria-label={`Lihat sumber ${n}`}
            aria-pressed={activeCitation === n}
            className={cn(
              "mx-0.5 inline-flex h-5 min-w-5 -translate-y-0.5 items-center justify-center rounded-sm bg-mark-soft px-1 align-middle text-[11px] leading-none font-bold text-mark-foreground ring-1 ring-mark transition-colors hover:bg-mark focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none",
              activeCitation === n && "bg-mark ring-2 ring-mark-foreground/60",
            )}
          >
            {n}
          </button>
        );
      }
      return <Fragment key={key}>{part}</Fragment>;
    });
  }

  return (
    <div className="flex flex-col gap-3 leading-relaxed">
      {parseBlocks(text).map((block, b) => {
        if (block.kind === "p") {
          return (
            <p key={b}>
              {block.lines.map((line, l) => (
                <Fragment key={l}>
                  {l > 0 ? <br /> : null}
                  {inline(line, `${b}-${l}`)}
                </Fragment>
              ))}
            </p>
          );
        }
        const List = block.kind;
        return (
          <List
            key={b}
            className={cn("flex flex-col gap-1 pl-5", List === "ul" ? "list-disc" : "list-decimal")}
          >
            {block.items.map((item, i) => (
              <li key={i}>{inline(item, `${b}-${i}`)}</li>
            ))}
          </List>
        );
      })}
    </div>
  );
}
