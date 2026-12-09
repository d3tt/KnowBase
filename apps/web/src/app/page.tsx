import Link from "next/link";

import { Logo } from "@/components/brand/logo";
import { ApiStatus } from "@/components/system/api-status";
import { Button } from "@/components/ui/button";

/** Urutan kerja yang sebenarnya, karena itu diberi nomor. */
const steps = [
  {
    title: "Unggah PDF",
    text: "Kebijakan, SOP, buku panduan. KnowBase membaca setiap halaman dan mengindeksnya.",
  },
  {
    title: "Tanya seperti biasa",
    text: "Tulis pertanyaan dalam bahasa sehari-hari, misalnya soal cuti, klaim, atau prosedur IT.",
  },
  {
    title: "Cek sumbernya",
    text: "Setiap kalimat penting diberi nomor sumber. Klik nomornya untuk melihat kutipan dan halamannya.",
  },
];

function DemoAnswer() {
  return (
    <figure
      aria-label="Contoh jawaban KnowBase"
      className="relative flex flex-col gap-5 rounded-xl border bg-card p-6 shadow-[0_1px_0_var(--border),0_24px_48px_-24px_oklch(0.24_0.07_270/0.35)] sm:p-7"
    >
      <p className="self-end rounded-lg rounded-br-sm bg-primary px-4 py-2.5 text-sm text-primary-foreground">
        Berapa hari cuti tahunan untuk karyawan tetap?
      </p>
      <p className="leading-relaxed">
        Karyawan tetap yang sudah bekerja minimal 12 bulan berturut-turut berhak atas{" "}
        <strong>14 hari kerja</strong> cuti tahunan per tahun.{" "}
        <span className="inline-flex h-5 min-w-5 -translate-y-0.5 items-center justify-center rounded-sm bg-mark px-1 align-middle text-[11px] font-bold text-mark-foreground">
          1
        </span>
      </p>
      <blockquote className="flex flex-col gap-2 border-l-2 border-mark pl-4">
        <p className="font-serif text-[0.95rem] leading-relaxed text-foreground/85">
          Setiap karyawan tetap yang telah bekerja minimal 12 bulan berturut-turut berhak atas{" "}
          <mark className="highlight">cuti tahunan sebanyak 14 (empat belas) hari kerja</mark> per
          tahun.
        </p>
        <footer className="text-xs text-muted-foreground">
          <span className="font-semibold text-foreground">Sumber 1:</span> Kebijakan Cuti Karyawan,
          halaman 1
        </footer>
      </blockquote>
      <figcaption className="sr-only">
        Contoh: pertanyaan, jawaban dengan nomor sumber, dan kutipan dokumen yang menjadi buktinya.
      </figcaption>
    </figure>
  );
}

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-6 py-5">
        <Link href="/" className="text-ink dark:text-foreground">
          <Logo />
        </Link>
        <nav aria-label="Akun" className="flex items-center gap-2">
          <Button asChild variant="ghost">
            <Link href="/login">Masuk</Link>
          </Button>
          <Button asChild>
            <Link href="/signup">Daftar</Link>
          </Button>
        </nav>
      </header>

      <main className="flex-1">
        <section className="mx-auto grid w-full max-w-6xl items-center gap-12 px-6 pt-10 pb-20 lg:grid-cols-[1.05fr_1fr] lg:gap-16 lg:pt-16">
          <div className="flex flex-col gap-6">
            <h1 className="text-4xl leading-[1.08] font-extrabold tracking-[-0.025em] text-ink sm:text-5xl lg:text-[3.6rem] dark:text-foreground">
              Tanya dokumen perusahaan. Dapat jawaban yang bisa dicek sampai halamannya.
            </h1>
            <p className="max-w-xl text-lg leading-relaxed text-muted-foreground">
              KnowBase membaca PDF internal tim Anda dan menjawab hanya dari isinya. Kalau
              jawabannya tidak ada di dokumen, KnowBase akan bilang tidak tahu.
            </p>
            <div className="flex flex-wrap gap-3">
              <Button asChild size="lg" className="h-11 px-7 text-base">
                <Link href="/signup">Buat akun gratis</Link>
              </Button>
              <Button asChild size="lg" variant="outline" className="h-11 px-7 text-base">
                <Link href="/login">Saya sudah punya akun</Link>
              </Button>
            </div>
          </div>
          <DemoAnswer />
        </section>

        <section aria-labelledby="cara-kerja" className="border-y bg-card">
          <div className="mx-auto grid w-full max-w-6xl gap-10 px-6 py-16 lg:grid-cols-[1fr_2.4fr]">
            <h2
              id="cara-kerja"
              className="text-2xl font-bold tracking-tight text-ink dark:text-foreground"
            >
              Cara kerjanya
            </h2>
            <ol className="grid gap-8 sm:grid-cols-3">
              {steps.map((step, i) => (
                <li key={step.title} className="flex flex-col gap-2">
                  <span
                    aria-hidden
                    className="font-serif text-4xl leading-none font-semibold text-primary/70"
                  >
                    {i + 1}
                  </span>
                  <h3 className="font-semibold">{step.title}</h3>
                  <p className="text-sm leading-relaxed text-muted-foreground">{step.text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section
          aria-labelledby="jaminan"
          className="mx-auto grid w-full max-w-6xl gap-10 px-6 py-16 md:grid-cols-2"
        >
          <h2 id="jaminan" className="sr-only">
            Yang dijaga KnowBase
          </h2>
          <div className="flex flex-col gap-2">
            <h3 className="text-lg font-semibold">Tidak mengarang</h3>
            <p className="leading-relaxed text-muted-foreground">
              Nomor sumber diperiksa di server sebelum ditampilkan. Sumber yang tidak benar-benar
              dipakai tidak akan muncul.
            </p>
          </div>
          <div className="flex flex-col gap-2">
            <h3 className="text-lg font-semibold">Terpisah per organisasi</h3>
            <p className="leading-relaxed text-muted-foreground">
              Dokumen satu organisasi tidak pernah bisa dicari atau dibaca oleh organisasi lain.
            </p>
          </div>
        </section>
      </main>

      <footer className="border-t">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-6 text-sm text-muted-foreground">
          <p>KnowBase, asisten pengetahuan internal.</p>
          <ApiStatus compact />
        </div>
      </footer>
    </div>
  );
}
