import type { Metadata } from "next";
import { Geist_Mono, Plus_Jakarta_Sans, Source_Serif_4 } from "next/font/google";

import { Providers } from "@/components/providers";
import "./globals.css";

// Plus Jakarta Sans: huruf antarmuka (dirancang Tokotype untuk Jakarta).
const jakarta = Plus_Jakarta_Sans({
  variable: "--font-jakarta",
  subsets: ["latin"],
});

// Source Serif 4: dipakai khusus untuk kutipan isi dokumen, agar "suara dokumen" terbedakan.
const sourceSerif = Source_Serif_4({
  variable: "--font-source-serif",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: {
    default: "KnowBase",
    template: "%s · KnowBase",
  },
  description:
    "Enterprise AI Knowledge System: tanya dokumen perusahaan, dapatkan jawaban bersumber.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="id"
      className={`${jakarta.variable} ${sourceSerif.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="flex min-h-full flex-col font-sans">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
