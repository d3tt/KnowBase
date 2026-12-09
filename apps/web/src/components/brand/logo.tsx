import { cn } from "@/lib/utils";

/**
 * Tanda KnowBase: selembar halaman dengan sudut terlipat dan satu sapuan stabilo.
 * Di atas panel tinta, set `[--logo-line:var(--ink)]` agar garis teks tetap terlihat.
 */
export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden className={cn("size-7 shrink-0", className)}>
      <path d="M7 3h13l6 6v20H7z" fill="currentColor" />
      <path
        d="M20 3v6h6"
        fill="none"
        stroke="var(--logo-line,var(--background))"
        strokeOpacity=".35"
      />
      <rect x="10.5" y="13" width="12" height="3.2" rx="1" fill="var(--mark)" />
      <rect
        x="10.5"
        y="19"
        width="9"
        height="1.6"
        rx=".8"
        fill="var(--logo-line,var(--background))"
        opacity=".55"
      />
      <rect
        x="10.5"
        y="23"
        width="11"
        height="1.6"
        rx=".8"
        fill="var(--logo-line,var(--background))"
        opacity=".55"
      />
    </svg>
  );
}

export function Logo({ className }: { className?: string }) {
  return (
    <span
      className={cn("inline-flex items-center gap-2 text-lg font-bold tracking-tight", className)}
    >
      <LogoMark />
      KnowBase
    </span>
  );
}
