# KnowBase — Development Log

## Fase 0 — Discovery & Planning (2026-12-07)

### Yang dikerjakan
- Memeriksa environment kerja Claude (container cloud Linux) dan komputer user yang terhubung (Windows, "detr").
- Mencari dokumentasi proyek yang sudah ada: **tidak ada** (folder kerja kosong, tidak ada repo GitHub di pengaturan proyek, tidak ada PRD).
- Memverifikasi model OpenAI di dokumentasi resmi (developers.openai.com: Models, Pricing, Deprecations).
- Membuat dokumen perencanaan.

### File dibuat
- `PROJECT_PLAN.md`, `ARCHITECTURE.md`, `DATABASE_SCHEMA.md`, `DEVELOPMENT_LOG.md`

### Perintah yang dijalankan
- `pwd; ls -la` → `/home/user`, kosong.
- Cek versi tools (lihat tabel di bawah), `docker info`, `free -h`, `df -h`.

### Status environment (container cloud tempat Claude bekerja)
| Tool | Status |
|---|---|
| Node.js | v22.23.5 ✅ |
| npm / pnpm | 10.9.9 / 10.28.0 ✅ |
| Python | 3.13.18 ✅ |
| uv (Python package manager) | 0.11.32 ✅ |
| Git | 2.43.0 ✅ |
| Docker | 29.9.3 ✅ (untuk Postgres+pgvector lokal saat tes) |
| psql | 16.15 ✅ |
| GitHub CLI | 2.89.0 ✅ |
| Supabase CLI | ❌ belum ada (bisa dipakai lewat `npx supabase`) |
| Vercel CLI | ❌ belum ada (dibutuhkan di Fase 9) |

Komputer user (Windows): terhubung, tetapi belum ada folder yang dibagikan.
Konektor tersedia: Supabase, Vercel (bisa dipakai di Fase 2 & 9 dengan izin user).

### Tes
- Belum ada kode, jadi belum ada tes. Tidak ada klaim fitur yang berjalan.

### Error
- Tidak ada.

### Isu tersisa
- Rumah proyek belum ditentukan. File di container cloud hilang dalam 30 hari; butuh repo GitHub atau folder di komputer user.
- Butuh proyek Supabase (Fase 2) dan OpenAI API key (Fase 4).

### Langkah berikutnya
- Setelah user menyetujui rencana dan memilih rumah proyek: **Fase 1 — Inisialisasi Proyek**.

## Fase 1 — Inisialisasi Proyek (2026-12-08)

### Yang dikerjakan
- Monorepo: `apps/web` (Next.js) dan `apps/api` (FastAPI), di branch `phase-1/init`.
- **Frontend**: Next.js 16.5.1 (App Router, TypeScript, Tailwind 4, Turbopack, Cache Components aktif),
  komponen shadcn/ui (button, card, badge), TanStack Query, React Hook Form, Zod, Supabase JS (dipasang, dipakai Fase 2).
  - `src/lib/env.ts`: validasi env publik dengan Zod.
  - `src/lib/api-client.ts`: wrapper `fetch` dengan timeout, Bearer token, dan `ApiError` standar.
  - Halaman beranda dengan kartu **Status sistem** yang memanggil `GET /health`.
  - `error.tsx`, `global-error.tsx`, `not-found.tsx` (pesan Bahasa Indonesia).
  - Vitest + Testing Library, Prettier.
- **Backend**: FastAPI + uv (Python 3.13). SQLAlchemy, psycopg, Alembic, PyMuPDF, openai sudah dipasang untuk fase berikutnya.
  - `core/config.py`: settings dari env, rahasia sebagai `SecretStr`, nilai kosong diabaikan, CORS wildcard ditolak di production.
  - `core/errors.py`: format error tunggal `{"error": {code, message, request_id}}`; error 500 tidak membocorkan detail; error validasi tidak mengembalikan input.
  - `core/middleware.py`: `X-Request-ID` di setiap respons + log akses.
  - `/docs` dan `/openapi.json` dimatikan di production.
- `.gitignore`, `.gitattributes` (LF), `.editorconfig`, `README.md`, `CLAUDE.md`, CI GitHub Actions.

### File utama dibuat/diubah
`README.md`, `CLAUDE.md`, `.gitignore`, `.gitattributes`, `.editorconfig`, `.github/workflows/ci.yml`,
`apps/web/**` (scaffold + `src/lib/*`, `src/components/*`, `src/app/*`, `vitest.config.mts`, `.env.example`),
`apps/api/**` (`app/main.py`, `app/core/*`, `app/api/health.py`, `tests/*`, `pyproject.toml`, `uv.lock`, `.env.example`).

### Perintah yang dijalankan
- `pnpm dlx create-next-app@latest web --ts --tailwind --eslint --app --src-dir --use-pnpm --yes`
- `pnpm add ...` / `pnpm add -D ...`
- `uv init --app --name knowbase-api --python 3.13` lalu `uv add ...`
- Tes & cek (lihat di bawah), `pnpm build`, `uv run uvicorn app.main:app`, `pnpm start`, Chrome headless.

### Tes yang dijalankan (hasil aktual)
| Cek | Hasil |
|---|---|
| Backend `pytest` (15 tes: health, request-id, 404/405/422/500, CORS, config, docs production) | ✅ 15 passed |
| Backend `ruff check`, `ruff format --check`, `mypy --strict` | ✅ bersih |
| Frontend `vitest` (7 tes: env, api-client, komponen ApiStatus sukses & gagal) | ✅ 7 passed |
| Frontend `eslint`, `prettier --check`, `tsc --noEmit` | ✅ bersih |
| Frontend `next build` | ✅ sukses |
| `curl /health` | ✅ 200 + `X-Request-ID` |
| CORS preflight dari `http://localhost:3000` | ✅ diizinkan; origin lain tidak |
| Browser (Chrome headless) membuka `localhost:3000` dengan backend hidup | ✅ "Backend terhubung · v0.1.0 · development" |
| Browser dengan backend dimatikan | ✅ "Backend tidak dapat dihubungi" + tombol "Coba lagi" |

### Error yang ditemui & solusinya
1. `shadcn init` gagal: host `ui.shadcn.com` diblokir dari environment cloud Claude.
   Solusi: kode komponen resmi diambil dari repo GitHub shadcn-ui (button, card, badge) dan `components.json` ditulis manual.
   Di komputer Anda, `pnpm dlx shadcn@latest add <komponen>` tetap bisa dipakai.
2. Vitest 5 / jsdom 31 butuh Node 24.15+, sedangkan environment memakai Node 22. Solusi: pakai Vitest 4 + jsdom 27 (mendukung Node 20/22/24).
3. `tsc` tidak mengenal `LayoutProps` (tipe yang digenerate Next.js). Solusi: script `typecheck` menjalankan `next typegen` dulu.
4. Tes health membaca settings global, bukan settings tes. Solusi: settings disimpan di `app.state` dan dibaca lewat dependency `SettingsDep`.

### Isu tersisa
- CI GitHub Actions baru akan terbukti setelah push pertama (dipantau).
- `next.config.ts` memakai `cacheComponents` (default scaffold Next 16.5); perlu diperhatikan saat membuat halaman dengan data dinamis di Fase 2+.
- Peringatan peer-dependency `eslint-plugin-import` vs ESLint 10 berasal dari scaffold resmi; tidak mempengaruhi lint.

### Langkah berikutnya
**Fase 2 — Database & Autentikasi**: butuh proyek Supabase.

## Fase 2 — Database & Autentikasi (2026-12-08)

### Keputusan teknis
- **Proyek Supabase** `knowbase` dibuat (paket gratis, region `ap-southeast-1` Singapura, terdekat ke Indonesia).
- **Migrasi = file SQL** di `supabase/migrations/` (bukan Alembic). Satu sumber kebenaran yang bisa diterapkan ke Supabase
  (MCP / `supabase db push`) dan ke Postgres lokal/CI (`uv run python -m app.db.migrate --shim`). Alembic dihapus dari rencana.
- **Role database khusus `knowbase_api`** (bukan superuser `postgres`) untuk backend. RLS aktif di semua tabel; role ini punya
  policy akses penuh, sedangkan `anon`/`authenticated` tidak punya akses (kecuali membaca/mengubah profil sendiri).
- **Foreign key gabungan** `(organization_id, id)` mencegah data "nyasar" antar organisasi di level database
  (mis. dokumen tidak bisa ditaruh di collection milik organisasi lain).
- **Trigger pendaftaran**: user baru otomatis mendapat profil, organisasi pribadi (role owner) dan collection "Umum".
- **Verifikasi token** di FastAPI: JWKS (ES256/RS256) diverifikasi lokal; token HS256 diverifikasi dengan secret bila ada,
  atau ditanyakan ke Supabase Auth (`/auth/v1/user`) dengan cache 60 detik. Tidak ada rahasia di frontend.
- **Frontend auth**: `@supabase/supabase-js` (PKCE) hanya untuk login; data selalu lewat FastAPI. Penjaga halaman di sisi klien
  (`AppGate`) hanya untuk UX; keamanan ditegakkan backend. Paket `@supabase/ssr` dihapus karena tidak diperlukan.
- Akses non-anggota ke organisasi dibalas **404** (bukan 403) agar keberadaan organisasi lain tidak bocor.

### Keterbatasan environment & solusinya
- Dari environment cloud Claude, `*.supabase.co` dan `api.openai.com` **diblokir**. Solusi:
  - Migrasi diterapkan ke Supabase lewat konektor Supabase (MCP), lalu diverifikasi dengan query & Supabase advisor.
  - Pengembangan & tes memakai Postgres+pgvector di Docker dan **mock Supabase Auth** (`apps/api/devtools/mock_supabase_auth.py`)
    yang menandatangani token ES256 persis seperti Supabase, sehingga jalur verifikasi JWKS asli ikut teruji.
- Satu migrasi kecil (`20261208000300`, index tambahan) belum terpasang di Supabase karena konektor meminta konfirmasi;
  akan diterapkan ulang (versi tanpa `drop index`).

### File utama
`supabase/migrations/*.sql`, `supabase/local/00_supabase_shim.sql`, `apps/api/app/core/{auth,deps,config}.py`,
`apps/api/app/db/{session,models,migrate}.py`, `apps/api/app/modules/organizations/*`, `apps/api/devtools/mock_supabase_auth.py`,
`apps/web/src/{lib/supabase.ts, components/auth/*, components/app/*, app/(auth)/*, app/(app)/*, app/auth/callback}`,
`e2e/test_auth_flow.py`, CI (service Postgres).

### Tes (hasil aktual)
| Cek | Hasil |
|---|---|
| Backend pytest (38 tes: JWT ES256/HS256/remote, klaim salah, alg none, isolasi organisasi, peran, RLS anon/authenticated, role API tak bisa baca `auth.users`) | ✅ 38 passed |
| Backend ruff, mypy strict | ✅ |
| Frontend vitest (19 tes: schema & open-redirect, form login, pesan error) | ✅ 19 passed |
| Frontend lint, typecheck, build | ✅ |
| Supabase: 9 tabel, RLS aktif di 9/9, pgvector 0.8.2, bucket `documents` private, security advisor | ✅ 0 temuan keamanan |
| E2E browser (Playwright + Chrome): daftar → dashboard → keluar → proteksi halaman → password salah → login → menu mobile | ✅ semua langkah |

### Isu tersisa
- Login sungguhan ke Supabase belum bisa diuji dari environment ini (jaringan diblokir); akan diverifikasi setelah deploy (Fase 9).
- Pengaturan Supabase Auth (Site URL, redirect URL, konfirmasi email) harus disesuaikan dengan domain produksi di Fase 9.

## Fase 3 — Manajemen Dokumen (2026-12-08)

### Yang dikerjakan
- **API dokumen** (`/orgs/{org}/documents`): unggah (admin/owner), daftar dengan pencarian & filter status/collection,
  detail, hapus (admin/owner), proses ulang, dan tautan unduh sementara (signed URL, 5 menit).
- **Validasi file berlapis**: ekstensi `.pdf`, *magic bytes* `%PDF-`, ukuran ≤ 20 MB (dibaca maksimal batas+1 byte),
  PDF bisa dibuka PyMuPDF, tidak terkunci password, 1–300 halaman, deteksi duplikat per organisasi (SHA-256).
- **Penyimpanan**: antarmuka `StorageBackend` dengan `SupabaseStorage` (produksi, bucket private) dan `LocalStorage`
  (dev/tes, tautan bertanda tangan HMAC). `LocalStorage` ditolak di production oleh validasi konfigurasi.
- `GET /orgs/{org}/collections` (daftar collection + jumlah dokumen) untuk pilihan saat unggah.
- **Halaman Dokumen**: tabel status (Menunggu/Diproses/Siap/Gagal, auto-refresh 3 detik saat ada yang diproses),
  pencarian, filter, dialog unggah drag-and-drop dengan validasi di browser, buka PDF di tab baru, hapus dengan konfirmasi.
  Tombol unggah/hapus hanya tampil untuk admin/owner (backend tetap menegakkan izin).
- PDF contoh perusahaan fiktif: `samples/make_samples.py` (Kebijakan Cuti, Panduan IT, Buku Panduan Karyawan).

### Error & perbaikan
- Tes dan database dev berbagi role `knowbase_api` (role berlaku se-cluster) → password tes disamakan (`localdev`).
- Form login/daftar sempat terkirim lewat GET (password di URL) saat JavaScript gagal dimuat (server lama masih berjalan).
  Perbaikan: form memakai `method="post"` sehingga kredensial tidak pernah masuk ke URL.

### Tes (hasil aktual)
| Cek | Hasil |
|---|---|
| Backend pytest (56 tes; +18 untuk dokumen: validasi magic bytes/ukuran/rusak/terenkripsi/halaman, duplikat, izin peran, akses lintas organisasi, upload ke collection org lain, signed URL & tautan dipalsukan, hapus file) | ✅ 56 passed |
| Frontend vitest (22 tes) + lint + typecheck + build | ✅ |
| E2E browser: halaman kosong → validasi file .txt → unggah PDF → tolak duplikat → pencarian → buka PDF (signed URL) → hapus | ✅ |

## Fase 4 — Pipeline RAG (2026-12-08)

### Yang dikerjakan
- **Ingestion**: ekstraksi per halaman (PyMuPDF), pembersihan teks (header/footer berulang, nomor halaman,
  hyphenation, penggabungan baris), chunking per halaman berbasis karakter (1600/overlap 200), embedding batch,
  simpan ke pgvector dalam satu transaksi. Antrian di tabel `documents` dengan `SKIP LOCKED`, retry 3x untuk
  error sementara, pesan jelas untuk PDF hasil scan. Worker thread berjalan otomatis bersama API.
- **Penyedia AI** di balik antarmuka (`ai/providers.py`): OpenAI (Responses API streaming, `store=False`) dan
  penyedia `fake` untuk development/tes tanpa internet (ditolak di production).
- **Pencarian vektor** dengan filter organisasi/collection/status di dalam SQL + `hnsw.iterative_scan`.
- **Chat RAG** (`POST /orgs/{org}/chat`, SSE): prompt dengan sumber bernomor, perlindungan prompt injection,
  sentinel "tidak cukup informasi" yang tidak pernah tampil, **validasi sitasi** server-side, tanpa panggilan LLM
  bila tidak ada sumber relevan, konteks pertanyaan lanjutan, riwayat percakapan (pribadi per user),
  ganti judul/hapus percakapan, endpoint pencarian untuk debugging.
- **Rate limit** per user (chat 20/menit, unggah 10/menit; di memori, cukup untuk 1 instance).
- **Evaluasi**: 24 pertanyaan (`app/eval/questions.json`) + script `python -m app.eval.run`. Dokumentasi: `docs/RAG.md`.

### Keputusan teknis
- **Teks + penanda `[n]` + sentinel, bukan JSON structured output**: supaya jawaban bisa di-stream kata demi kata;
  backend tetap memvalidasi setiap nomor sitasi.
- **Chunk berbasis karakter, bukan token (`tiktoken`)**: deterministik, tanpa unduhan tokenizer; ~4 karakter ≈ 1 token.
- **`RAG_MIN_SIMILARITY` diturunkan ke 0.2** sampai dikalibrasi dengan OpenAI sungguhan (Fase 9).
- Percakapan bersifat pribadi: anggota lain di organisasi yang sama mendapat 404.

### Error & perbaikan
- mypy: `**kwargs` ke `responses.create` tidak cocok dengan overload → parameter `reasoning` dikirim eksplisit
  (`openai.omit` bila kosong).
- **Bug retry ditemukan oleh tes**: jumlah percobaan selalu terbaca 1 karena objek ORM di memori basi (klaim job
  memakai SQL mentah, dan rollback tanpa transaksi aktif tidak me-refresh objek) → dokumen dicoba ulang tanpa
  henti. Perbaikan: baca ulang `attempts` langsung dari database dan `populate_existing=True`.

### Tes (hasil aktual)
| Cek | Hasil |
|---|---|
| Backend pytest (91 tes; +35: pembersihan & chunking, validasi sitasi, prompt injection, sentinel, alur chat SSE, sitasi halaman tepat, isolasi pencarian antar organisasi, percakapan pribadi, dokumen pending tidak dicari, filter collection, retry, rate limit, AI tidak dikonfigurasi, AI error) | ✅ 91 passed |
| ruff, ruff format, mypy | ✅ |
| Evaluasi dengan penyedia `fake` | recall@1 0.95 · MRR 0.975 · jawaban 0.79 · sitasi 0.80 (hanya uji alur) |

### Isu tersisa
- Evaluasi dengan OpenAI sungguhan & kalibrasi threshold menunggu deploy (Fase 9): api.openai.com diblokir dari environment ini, dan butuh OpenAI API key.
- Rate limiter di memori: bila API di-scale ke beberapa instance, pindahkan ke database/Redis.

## Fase 5 — Antarmuka Chat (2026-12-08)

### Yang dikerjakan
- Halaman **Chat** (`/chat`, percakapan aktif di `?c=<id>`) dengan tiga kolom: riwayat percakapan, thread, dan panel **Sumber**.
  Di layar kecil, riwayat dan sumber dibuka lewat panel geser.
- **Streaming**: jawaban tampil kata demi kata lewat SSE (`fetch` + pembaca stream sendiri, karena `EventSource` tidak
  bisa mengirim header Authorization). Tombol **Hentikan** membatalkan jawaban.
- **Sitasi**: nomor `[n]` di jawaban menjadi tombol; klik untuk melihat judul dokumen, halaman, dan kutipan di panel
  Sumber, plus tombol "Buka PDF halaman N" (signed URL, langsung ke halaman). Nomor yang tidak tervalidasi tidak bisa diklik.
- Jawaban dirender sebagai teks aman (paragraf, daftar, **tebal**), tidak pernah sebagai HTML.
- **Salin** jawaban beserta daftar sumbernya; **percakapan baru**; **riwayat** (ganti judul, hapus dengan konfirmasi);
  pilihan collection untuk percakapan baru; contoh pertanyaan; pesan jelas bila belum ada dokumen yang siap,
  bila jawaban tidak cukup informasi, dan bila AI gagal.
- Menu navigasi: Dashboard · Chat · Dokumen.

### Keputusan teknis
- URL percakapan diperbarui dengan `history.pushState/replaceState` (didukung router Next.js) agar tidak memuat ulang halaman
  saat percakapan baru dibuat di tengah streaming; `useSearchParams` dibungkus `Suspense` sesuai dokumentasi Next 16.
- Teks dari `delta` hanya sementara; setelah event `done`, pesan diganti dengan versi final yang sitasinya sudah divalidasi server.

### Error & perbaikan
- Tombol kirim keluar dari kotak input (posisi absolut dihitung dari form yang juga berisi teks bantuan) → dibungkus elemen sendiri.
- Tes E2E: locator ganda (label "Pertanyaan" juga cocok dengan tombol "Kirim pertanyaan") → pakai role `textbox`.

### Tes (hasil aktual)
| Cek | Hasil |
|---|---|
| Frontend vitest (31 tes; +9: parser SSE termasuk chunk terpotong & UTF-8 terbelah, klien chat & error 429, render jawaban/sitasi, anti-HTML, format salin) | ✅ 31 passed |
| Frontend lint, prettier, typecheck, build | ✅ |
| Backend (tidak berubah) | ✅ 91 passed |
| E2E browser (`e2e/test_chat_flow.py`): tanpa dokumen → unggah 3 PDF → worker memproses → tanya → jawaban streaming bersitasi → panel sumber (judul, halaman 1, kutipan) → pertanyaan lanjutan → muat ulang (riwayat tetap) → pertanyaan di luar dokumen ("tidak cukup informasi", tanpa sitasi) → tampilan mobile | ✅ semua langkah (dengan penyedia AI `fake`) |

## Fase 6 — Knowledge Management, Peran & Undangan (2026-12-08)

### Yang dikerjakan
- **Koleksi** (= kategori dokumen): halaman Koleksi dengan buat/ubah/hapus (admin/owner). Koleksi yang masih berisi
  dokumen tidak bisa dihapus (agar file tidak ikut terhapus diam-diam), dan organisasi selalu punya minimal satu koleksi.
- **Ubah dokumen**: ganti judul dan pindah koleksi. Saat dipindah, kolom koleksi di semua chunk ikut diperbarui
  dalam transaksi yang sama, sehingga filter koleksi di chat langsung benar.
- **Peran** owner/admin/member ditegakkan di backend:
  owner mengatur peran; admin mengelola dokumen/koleksi dan mengundang anggota biasa; member bertanya & melihat dokumen.
  Organisasi tidak pernah kehilangan owner terakhir. Anggota yang dikeluarkan/keluar kehilangan akses (404) dan
  riwayat chat-nya di organisasi itu dihapus.
- **Undangan** (tabel baru `organization_invitations`, migrasi `20261208000400`): admin membuat tautan undangan untuk
  email tertentu (berlaku 7 hari). Token acak 256-bit; database hanya menyimpan **hash SHA-256**-nya; tautan
  `/invite#token` memakai bagian `#` sehingga token tidak terkirim ke server/log; token dikirim ke API lewat body POST.
  Penerima harus masuk dengan email yang sama. Penerima yang belum punya akun bisa daftar lalu otomatis kembali ke undangan.
- Halaman **Tim**: ganti nama organisasi, undang (salin tautan), undangan tertunda (batalkan), daftar anggota
  (ubah peran, keluarkan, keluar sendiri). **Ganti organisasi** di menu akun untuk user dengan lebih dari satu organisasi.
- Istilah "collection" di UI diganti "Koleksi".

### Keputusan teknis
- "Kategori" pada rencana diwujudkan sebagai Koleksi (satu konsep, bukan dua) agar sederhana.
- Undangan via tautan yang dibagikan admin (belum kirim email otomatis): tidak butuh layanan email untuk MVP.
  Bisa ditambah kemudian (mis. Supabase Auth invite / Resend).

### Tes (hasil aktual)
| Cek | Hasil |
|---|---|
| Backend pytest (98 tes; +7 skenario besar: CRUD koleksi & aturannya, pindah dokumen + chunk, aturan peran & owner terakhir, aturan mengeluarkan anggota, alur undangan lengkap termasuk email salah/kedaluwarsa/dipakai ulang/dibatalkan, token tidak tersimpan mentah) | ✅ 98 passed |
| ruff, ruff format, mypy | ✅ |
| Frontend vitest (38 tes; +7: token undangan di hash & kedaluwarsa, aturan tombol keluarkan) + lint + typecheck + build | ✅ |
| E2E browser `e2e/test_team_flow.py`: buat koleksi → pindah & ganti judul dokumen → buat undangan → penerima buka tautan, daftar, terima → member tidak melihat tombol unggah → ganti organisasi → owner ubah peran & keluarkan | ✅ semua langkah |
| E2E regresi (auth, dokumen, chat) | ✅ |

## Fase 7 — Testing & QA (2026-12-08)

### Yang dikerjakan
- **Matriks keamanan otomatis**: tes membaca semua endpoint dari skema OpenAPI, lalu memastikan setiap endpoint privat
  menolak tanpa login (401) dan setiap endpoint organisasi menyembunyikan data dari organisasi lain (404).
  Endpoint baru di masa depan otomatis ikut diuji.
- Tes adaptor OpenAI dengan klien tiruan: batching, urutan, dimensi, streaming, pemetaan error.
- Tes Supabase Storage dengan HTTP tiruan, path traversal, worker latar belakang, dan smoke test script evaluasi.
- **Header keamanan** di API (nosniff, DENY, no-referrer, no-store, HSTS di HTTPS) dan di web (CSP frame-ancestors,
  Permissions-Policy, tanpa `X-Powered-By`).
- **Pemeriksa kebocoran rahasia** di bundle browser (`pnpm check:secrets`), dijalankan di CI.
- Audit dependensi (pip-audit, pnpm audit): 0 kerentanan diketahui. Cakupan kode backend 87% → **94%**.
- Migrasi `20261208000300` (index) dan `20261208000400` (undangan) diterapkan ke Supabase. Security advisor: 0 temuan.
- `TESTING.md` berisi hasil aktual dan keterbatasan.

### Tes (hasil aktual)
| Cek | Hasil |
|---|---|
| Backend pytest | ✅ 120 passed, cakupan 94% |
| Frontend vitest + lint + typecheck + build + check:secrets | ✅ 38 passed |
| E2E 4 skenario | ✅ |
| pip-audit / pnpm audit | ✅ 0 kerentanan |

## Fase 8 — UI/UX Polish & Aksesibilitas (2026-12-08)

### Yang dikerjakan
- **Audit aksesibilitas otomatis** (`e2e/test_accessibility.py`, memakai axe-core): memeriksa landing, login, daftar,
  dashboard, dokumen, chat (kosong & berisi jawaban), koleksi, dan tim di layar desktop dan mobile. Tes gagal bila
  ada pelanggaran tingkat *serious*/*critical*.
  - Audit pertama: **23 pelanggaran serius** → sekarang **0**.
  - Perbaikan: kontras teks abu-abu (`--muted-foreground`) dan hijau status "Siap" (`--success`) dinaikkan agar
    memenuhi WCAG AA (≥ 4.5:1); judul `<h1>` di halaman login/daftar/chat; urutan heading di halaman Tim;
    label tombol menu akun sekarang memuat nama yang terlihat; `<aside>` diberi nama unik (navigasi, riwayat, sumber).
- **Dashboard baru**: jumlah dokumen siap (+ yang sedang diproses), koleksi, dan percakapan; peringatan bila ada
  dokumen gagal (tautan langsung ke filter `?status=failed`); 5 percakapan terakhir; tombol cepat "Unggah dokumen"
  (hanya admin/owner) dan "Tanya dokumen".
- Tes E2E memilih tautan navigasi di dalam landmark "Navigasi utama" agar tidak bentrok dengan kartu dashboard.

### Keputusan teknis (ramah pemula)
- **Kenapa axe-core?** Ini mesin audit aksesibilitas standar industri (dipakai juga oleh Lighthouse). Menjalankannya
  di tes E2E berarti regresi aksesibilitas tertangkap sebelum rilis, bukan setelah ada keluhan pengguna.
- Statistik dashboard memakai endpoint yang sudah ada (tanpa endpoint baru), jadi tidak menambah permukaan keamanan.

### Tes (hasil aktual)
| Cek | Hasil |
|---|---|
| Audit aksesibilitas (desktop + mobile) | ✅ 0 pelanggaran serius/kritis |
| E2E auth, dokumen, chat, tim | ✅ |
| Frontend vitest + lint + typecheck + build + check:secrets | ✅ 38 passed |

## Fase 9 — Deploy & Rancangan UI Baru (2026-12-09)

**Deploy (Vercel + Supabase)**
- Frontend: project Vercel `knowbase` → https://knowbase-lemon.vercel.app. Backend: project `knowbase-api` (FastAPI, region sin1) → https://knowbase-api.vercel.app.
- Backend memakai `INGEST_MODE=inline`: Vercel tidak punya proses latar yang hidup terus, jadi antrean ingestion diproses lewat background task setelah unggah/reprocess/list. Batas unggah 4 MB (batas body Vercel ±4,5 MB).
- Masalah "Backend tidak dapat dihubungi": frontend dibuka dari URL deployment (`knowbase-xxxxxxxxx-det13.vercel.app`) yang tidak ada di `CORS_ORIGINS`. Solusi (PR #12): setting `CORS_ORIGIN_REGEX` yang ketat (wajib `^...$`, tanpa `.*`) untuk semua URL deployment/alias project web ini.

**Rancangan UI baru — konsep "arsip yang bisa ditanya"**
- Warna: tinta biru-tua untuk struktur & aksi, latar "kertas" dingin, dan **stabilo kuning khusus untuk bukti/sitasi** (nomor sumber, kutipan). Stabilo sengaja tidak dipakai untuk dekorasi lain supaya mata langsung menemukan bukti.
- Huruf: Plus Jakarta Sans (antarmuka; dirancang untuk Jakarta) dan Source Serif 4 khusus untuk kutipan isi dokumen, agar "suara dokumen" terbedakan dari jawaban AI.
- Landing: contoh jawaban nyata dari PDF contoh (cuti 14 hari, halaman 1) dengan kutipan berstabilo; "Cara kerjanya" 3 langkah; status layanan di footer.
- Login/daftar: layar terbagi, panel tinta dengan contoh kutipan. Sidebar aplikasi berwarna tinta dengan penanda aktif stabilo. Dashboard menampilkan panduan "Mulai dalam tiga langkah" saat belum ada dokumen.
- Verifikasi: unit test 38/38, lint, typecheck, build; E2E auth/dokumen/chat/tim lulus; axe-core 0 pelanggaran serius/kritis (audit kini menunggu transisi CSS selesai agar kontras tidak salah ukur).
