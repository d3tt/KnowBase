# KnowBase Web (Next.js)

Frontend KnowBase. Lihat [README utama](../../README.md) untuk gambaran proyek.

## Menjalankan

```bash
pnpm install
cp .env.example .env.local   # lalu isi nilainya
pnpm dev                     # http://localhost:3000
```

## Perintah

| Perintah                    | Fungsi                              |
| --------------------------- | ----------------------------------- |
| `pnpm dev`                  | server development                  |
| `pnpm build` / `pnpm start` | build & jalankan versi production   |
| `pnpm lint`                 | ESLint                              |
| `pnpm typecheck`            | cek tipe TypeScript                 |
| `pnpm test`                 | tes unit (Vitest + Testing Library) |
| `pnpm format`               | rapikan kode (Prettier)             |

## Catatan

- Komponen UI di `src/components/ui` berasal dari shadcn/ui (kode disalin ke proyek, bukan library).
  Tambah komponen baru dengan `pnpm dlx shadcn@latest add <nama>`.
- Variabel `NEXT_PUBLIC_*` terlihat oleh browser. Jangan menaruh rahasia di sana.
- Next.js versi ini membawa dokumentasinya sendiri di `node_modules/next/dist/docs/` (lihat `AGENTS.md`).
