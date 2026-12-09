import Link from "next/link";

import { Logo } from "@/components/brand/logo";

export default function AuthLayout({ children }: LayoutProps<"/">) {
  return (
    <div className="grid flex-1 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
      <aside
        aria-label="Tentang KnowBase"
        className="relative hidden flex-col justify-between overflow-hidden bg-ink p-10 text-ink-foreground [--logo-line:var(--ink)] lg:flex xl:p-14"
      >
        <Link href="/" className="self-start">
          <Logo />
        </Link>
        <div className="flex max-w-md flex-col gap-6">
          <p className="font-serif text-2xl leading-snug">
            &ldquo;Sisa cuti tahunan dapat dibawa ke tahun berikutnya paling banyak{" "}
            <mark className="highlight">5 (lima) hari</mark> dan harus digunakan sebelum 31
            Maret.&rdquo;
          </p>
          <p className="text-sm text-ink-muted">
            Contoh kutipan yang ditampilkan KnowBase sebagai bukti jawaban, lengkap dengan nama
            dokumen dan halamannya.
          </p>
        </div>
        <p className="text-xs text-ink-muted">Jawaban dari dokumen Anda sendiri, bukan tebakan.</p>
      </aside>
      <div className="flex flex-col items-center justify-center gap-8 px-4 py-12 sm:px-8">
        <header className="lg:hidden">
          <Link href="/" className="text-ink dark:text-foreground">
            <Logo />
          </Link>
        </header>
        <main className="w-full max-w-sm">{children}</main>
      </div>
    </div>
  );
}
