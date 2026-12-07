# KnowBase — Project Plan

> Enterprise AI Knowledge System. Status: **Fase 0 selesai (perencanaan)**. Belum ada kode.
> Terakhir diperbarui: 2026-12-07

## 1. Tujuan produk

Perusahaan mengunggah dokumen internal (PDF dulu), lalu karyawan bertanya dalam bahasa alami
dan mendapat jawaban **yang hanya berdasarkan dokumen**, lengkap dengan **nama dokumen dan nomor halaman**.
Jika dokumen tidak memuat jawabannya, sistem harus bilang begitu, bukan mengarang.

### Definisi "MVP selesai"
1. User bisa daftar, login, dan otomatis punya satu organisasi.
2. User bisa unggah PDF ke sebuah collection, melihat status pemrosesan (`pending → processing → ready / failed`).
3. User bisa bertanya di chat dan mendapat jawaban + sitasi (dokumen + halaman) yang bisa diklik.
4. Pertanyaan yang tidak ada jawabannya di dokumen dijawab "dokumen tidak memuat informasi yang cukup".
5. Data satu organisasi **tidak pernah** bisa diakses organisasi lain (dibuktikan dengan tes).
6. Riwayat percakapan tersimpan dan bisa dibuka lagi.
7. Frontend dan backend ter-deploy dan diverifikasi di produksi.

### Di luar MVP (sengaja ditunda)
OCR untuk PDF hasil scan, DOCX/TXT/MD (setelah pipeline PDF stabil), SSO/SAML, permission per-dokumen,
analitik, multi-bahasa UI, billing.

## 2. Keputusan stack (ringkas)

| Lapisan | Pilihan | Catatan |
|---|---|---|
| Frontend | Next.js (App Router) + TypeScript + Tailwind + shadcn/ui + TanStack Query + React Hook Form + Zod | Sesuai brief |
| Backend | Python + FastAPI + Pydantic + SQLAlchemy 2 (+ Alembic untuk migrasi) | Sesuai brief |
| PDF | PyMuPDF | Ekstraksi teks per halaman |
| DB | Supabase Postgres + pgvector | Satu database untuk data & vektor |
| File | Supabase Storage (bucket **private**) | |
| Auth | Supabase Auth; backend memverifikasi JWT | |
| AI | OpenAI API, SDK resmi `openai` (Python) | Tanpa LangChain di MVP (lihat ARCHITECTURE.md §7) |
| Embedding | `text-embedding-3-small` | Terverifikasi aktif di docs OpenAI, 7 Des 2026 |
| Chat model | default `gpt-6.2-sol`, alternatif murah `gpt-6-luna` | Diatur lewat env var, bukan hard-coded |
| Deploy | Vercel (frontend), Render/Railway (backend), Supabase | |

Hasil cek model OpenAI (7 Des 2026, dari dokumentasi resmi):
- `gpt-6.2-sol`: disarankan OpenAI untuk keseimbangan kualitas & biaya. $2 input / $10 output per 1M token, context 1,05 juta token, mendukung Responses API, streaming, structured outputs.
- `gpt-6-luna`: untuk volume tinggi & murah, $0,05 / $0,25 per 1M token.
- `text-embedding-3-small`: masih aktif, tidak ada di daftar deprecation, $0,02 per 1M token.
- Peringatan: `gpt-5`, `gpt-5-mini`, `gpt-5-nano` dimatikan 11 Des 2026; `gpt-4o`/`gpt-4.1` dimatikan 14 Jan 2027. Jangan pakai model-model itu.
- Model akan diuji dengan panggilan API nyata di Fase 4 sebelum dipakai.

## 3. Rencana per fase

Setiap fase mengikuti alur: tujuan → inspeksi → rencana → implementasi → jalankan/tes → perbaiki → verifikasi → update dokumentasi → ringkasan.
Fase berikutnya tidak dimulai bila ada error kritis.

| Fase | Isi | Hasil yang bisa diverifikasi | Butuh dari Anda |
|---|---|---|---|
| **0. Discovery & Planning** | Cek environment, 4 dokumen perencanaan | Dokumen ini | Pilih rumah proyek (GitHub / folder) |
| **1. Inisialisasi** | Monorepo, Next.js di `apps/web`, FastAPI di `apps/api`, env vars, error handling dasar, README, Git, CI lint+test | `pnpm dev` dan `uvicorn` jalan; `GET /health` → 200; lint & tes kosong lulus | — |
| **2. Database & Auth** | Migrasi SQL (9 tabel), pgvector, RLS, Supabase Auth, verifikasi JWT di FastAPI, auto-buat organisasi saat signup | Tes: login, token palsu ditolak, user org A tidak bisa baca org B | Proyek Supabase (bisa saya buat lewat konektor Supabase jika diizinkan) |
| **3. Manajemen Dokumen** | Upload PDF (validasi tipe via magic bytes, maks 20 MB), simpan ke Storage, list, hapus, status | Tes upload valid/invalid/terlalu besar, hapus menghapus file + chunk | — |
| **4. Pipeline RAG** | Ekstraksi per halaman, pembersihan teks, chunking, embedding, simpan ke pgvector, retrieval, prompt grounded, sitasi tervalidasi | Set evaluasi ~20 pertanyaan pada dokumen contoh; ukur recall@k sebelum memilih threshold | OpenAI API key |
| **5. Antarmuka Chat** | Chat UI, streaming jawaban, panel sumber, salin jawaban, percakapan baru, riwayat | Uji manual di browser + tes komponen | — |
| **6. Knowledge Management** | CRUD collection, kategori, status dokumen, peran sederhana (owner/admin/member) | Tes izin per peran | — |
| **7. Testing & QA** | Tes lengkap (auth, upload, ekstraksi, chunk, embedding, vector search, RAG, akurasi sitasi, akses ilegal, error) | `TESTING.md` berisi hasil aktual | — |
| **8. UI/UX Polish** | Dashboard, navigasi, responsif, empty/loading/error state, aksesibilitas | Audit aksesibilitas + screenshot | — |
| **9. Deployment** | Env produksi, migrasi, deploy web & API, CORS, izin storage, verifikasi produksi, `DEPLOYMENT.md` | Smoke test di URL produksi | Akun Vercel & Render/Railway |

## 4. Pertanyaan terbuka (tidak memblokir Fase 1)
1. Rumah proyek: repo GitHub (disarankan) atau folder di komputer Anda? **Ini memblokir Fase 1.**
2. Siapa yang boleh mendaftar? Default MVP: siapa saja bisa daftar dan mendapat organisasi sendiri; anggota lain diundang oleh owner (Fase 6).
3. Bahasa dokumen & pertanyaan mayoritas Bahasa Indonesia? (mempengaruhi set evaluasi di Fase 4). Asumsi: ya, campur Inggris.
4. Batas ukuran file: asumsi 20 MB / 300 halaman per PDF untuk MVP.
5. Anggaran biaya OpenAI per bulan? Mempengaruhi pilihan default `gpt-6.2-sol` vs `gpt-6-luna`.
