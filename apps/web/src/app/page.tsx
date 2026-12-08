import { BookOpenText, FileSearch, MessagesSquare, ShieldCheck } from "lucide-react";

import { ApiStatus } from "@/components/system/api-status";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const pillars = [
  {
    icon: FileSearch,
    title: "Dokumen jadi pengetahuan",
    text: "Unggah PDF kebijakan, SOP, dan manual. KnowBase mengekstrak dan mengindeksnya.",
  },
  {
    icon: MessagesSquare,
    title: "Tanya dalam bahasa sehari-hari",
    text: "Jawaban hanya disusun dari isi dokumen Anda, bukan dari tebakan.",
  },
  {
    icon: BookOpenText,
    title: "Setiap jawaban bersumber",
    text: "Nama dokumen dan nomor halaman selalu ditampilkan agar bisa diverifikasi.",
  },
  {
    icon: ShieldCheck,
    title: "Data terisolasi per organisasi",
    text: "Dokumen satu organisasi tidak pernah terlihat oleh organisasi lain.",
  },
];

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-10 px-6 py-16">
      <header className="flex flex-col gap-3">
        <p className="text-muted-foreground text-sm font-medium tracking-wide uppercase">
          Enterprise AI Knowledge System
        </p>
        <h1 className="text-4xl font-semibold tracking-tight">KnowBase</h1>
        <p className="text-muted-foreground max-w-2xl text-lg">
          Satu tempat untuk menemukan jawaban dari dokumen internal perusahaan, lengkap dengan
          sumber dan halamannya.
        </p>
      </header>

      <Card>
        <CardHeader>
          <CardTitle>Status sistem</CardTitle>
          <CardDescription>
            Fase 1: kerangka aplikasi. Fitur utama menyusul per fase.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ApiStatus />
        </CardContent>
      </Card>

      <section aria-labelledby="pillars" className="flex flex-col gap-4">
        <h2 id="pillars" className="sr-only">
          Kemampuan utama
        </h2>
        <ul className="grid gap-4 sm:grid-cols-2">
          {pillars.map(({ icon: Icon, title, text }) => (
            <li key={title} className="flex gap-3 rounded-lg border p-4">
              <Icon className="text-muted-foreground mt-0.5 size-5 shrink-0" aria-hidden />
              <div className="flex flex-col gap-1">
                <h3 className="font-medium">{title}</h3>
                <p className="text-muted-foreground text-sm">{text}</p>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
