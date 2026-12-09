"use client";

import { ExternalLink, FileText } from "lucide-react";
import { useEffect, useRef } from "react";

import { Button } from "@/components/ui/button";
import { useOpenDocument } from "@/hooks/use-documents";
import { openInNewTab } from "@/lib/open-tab";
import type { Citation } from "@/lib/types";
import { cn } from "@/lib/utils";

type Props = {
  orgId: string;
  citations: Citation[];
  active: number | null;
  onSelect: (n: number) => void;
};

export function SourcesPanel({ orgId, citations, active, onSelect }: Props) {
  const openDoc = useOpenDocument(orgId);
  const refs = useRef(new Map<number, HTMLLIElement>());

  useEffect(() => {
    if (active !== null) refs.current.get(active)?.scrollIntoView({ block: "nearest" });
  }, [active]);

  if (!citations.length) {
    return (
      <div className="flex flex-col items-center gap-2 px-4 py-10 text-center text-sm text-muted-foreground">
        <FileText className="size-6" aria-hidden />
        <p>Klik nomor sumber pada jawaban untuk melihat kutipan dokumennya di sini.</p>
      </div>
    );
  }

  return (
    <ol className="flex flex-col gap-3" aria-label="Sumber jawaban">
      {citations.map((c) => {
        const isActive = active === c.source_number;
        return (
          <li
            key={c.source_number}
            ref={(el) => {
              if (el) refs.current.set(c.source_number, el);
              else refs.current.delete(c.source_number);
            }}
            className={cn(
              "rounded-lg border bg-card p-3.5 text-sm transition-colors",
              isActive && "border-mark ring-1 ring-mark",
            )}
          >
            <button
              type="button"
              className="flex w-full items-start gap-2 text-left"
              onClick={() => onSelect(c.source_number)}
              aria-expanded={isActive}
            >
              <span className="mt-0.5 inline-flex size-5 shrink-0 items-center justify-center rounded-sm bg-mark text-[11px] font-bold text-mark-foreground">
                {c.source_number}
              </span>
              <span className="min-w-0">
                <span className="block font-medium break-words">{c.document_title}</span>
                <span className="text-xs text-muted-foreground">Halaman {c.page_number}</span>
              </span>
            </button>
            <blockquote
              className={cn(
                "mt-3 border-l-2 border-mark pl-3 font-serif text-[0.85rem] leading-relaxed whitespace-pre-line text-foreground/80",
                !isActive && "line-clamp-3",
              )}
            >
              {c.snippet}
            </blockquote>
            <div className="mt-2">
              {c.document_id ? (
                <Button
                  variant="link"
                  size="sm"
                  className="h-auto p-0 text-xs"
                  onClick={() =>
                    openInNewTab(() =>
                      openDoc.mutateAsync({ documentId: c.document_id!, page: c.page_number }),
                    )
                  }
                >
                  <ExternalLink aria-hidden />
                  Buka PDF halaman {c.page_number}
                </Button>
              ) : (
                <span className="text-xs text-muted-foreground italic">
                  Dokumen sumber sudah dihapus.
                </span>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
