import { CircleCheck, CircleX, Clock, LoaderCircle } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import type { DocumentStatus } from "@/lib/types";
import { cn } from "@/lib/utils";

const CONFIG: Record<DocumentStatus, { label: string; icon: typeof Clock; className: string }> = {
  pending: { label: "Menunggu", icon: Clock, className: "text-muted-foreground" },
  processing: {
    label: "Diproses",
    icon: LoaderCircle,
    className: "border-info/30 bg-info/10 text-info",
  },
  ready: {
    label: "Siap",
    icon: CircleCheck,
    className: "border-success/30 bg-success/10 text-success",
  },
  failed: {
    label: "Gagal",
    icon: CircleX,
    className: "border-destructive/30 bg-destructive/10 text-destructive",
  },
};

export const STATUS_LABEL: Record<DocumentStatus, string> = {
  pending: CONFIG.pending.label,
  processing: CONFIG.processing.label,
  ready: CONFIG.ready.label,
  failed: CONFIG.failed.label,
};

export function StatusBadge({ status }: { status: DocumentStatus }) {
  const { label, icon: Icon, className } = CONFIG[status];
  return (
    <Badge variant="outline" className={cn("gap-1", className)}>
      <Icon className={cn("size-3", status === "processing" && "animate-spin")} aria-hidden />
      {label}
    </Badge>
  );
}
