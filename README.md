# KnowBase — Enterprise AI Knowledge System

KnowBase memungkinkan perusahaan mengunggah dokumen internal (PDF, SOP, kebijakan HR, manual)
lalu bertanya dalam bahasa sehari-hari. Jawaban disusun **hanya dari isi dokumen** dan selalu
menyertakan **nama dokumen dan nomor halaman** sebagai sumber.

> Status: **Fase 1 (inisialisasi) selesai.** Baru kerangka aplikasi; fitur utama dibangun per fase.
> Lihat [PROJECT_PLAN.md](PROJECT_PLAN.md) dan [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md).

## Struktur repo

```
knowbase/
├── apps/
│   ├── web/    # Frontend: Next.js + TypeScript + Tailwind + shadcn/ui
│   └── api/    # Backend: Python + FastAPI
├── .github/workflows/ci.yml   # cek otomatis setiap push / pull request
├── PROJECT_PLAN.md            # rencana & fase
├── ARCHITECTURE.md            # rancangan sistem
├── DATABASE_SCHEMA.md         # rancangan database
└── DEVELOPMENT_LOG.md         # catatan per fase
```

## Teknologi (penjelasan singkat)

| Teknologi | Fungsinya | Perannya di KnowBase |
|---|---|---|
| **Next.js** | Framework React untuk membuat web app | Semua halaman yang dilihat user |
| **TypeScript** | JavaScript dengan tipe data | Mencegah bug karena salah tipe |
| **Tailwind CSS + shadcn/ui** | Styling & komponen UI siap pakai | Tampilan konsisten dan profesional |
| **TanStack Query** | Mengelola data dari server (loading, error, cache) | Daftar dokumen, chat, status |
| **React Hook Form + Zod** | Form & validasi input | Login, upload, buat collection |
| **FastAPI** | Framework API Python yang cepat | Otak backend: dokumen, pencarian, AI |
| **uv** | Pengelola package Python | Memasang dependency backend dengan cepat & terkunci |
| **Supabase** (Fase 2) | Postgres + Auth + Storage | Database, login, penyimpanan file |
| **pgvector** (Fase 2/4) | Pencarian vektor di Postgres | Mencari potongan dokumen yang relevan |
| **OpenAI API** (Fase 4) | Embedding & model chat | Memahami pertanyaan & menyusun jawaban |

## Prasyarat

- **Node.js 22.12+** dan **pnpm 10** (`npm install -g pnpm`)
- **Python 3.13** dan **uv** ([cara instal](https://docs.astral.sh/uv/getting-started/installation/))
- **Git**

Di Windows (PowerShell), uv bisa dipasang dengan:
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

## Menjalankan secara lokal

Buka **dua terminal**.

**Terminal 1 — backend**
```bash
cd apps/api
uv sync
cp .env.example .env          # Windows PowerShell: Copy-Item .env.example .env
uv run uvicorn app.main:app --reload --port 8000
```
Cek: buka http://localhost:8000/health → `{"status":"ok",...}`

**Terminal 2 — frontend**
```bash
cd apps/web
pnpm install
cp .env.example .env.local    # Windows PowerShell: Copy-Item .env.example .env.local
pnpm dev
```
Buka http://localhost:3000. Kartu **Status sistem** harus menampilkan **"Backend terhubung"**.
Jika backend mati, kartu itu menampilkan pesan error dan tombol "Coba lagi".

## Tes & pengecekan kualitas

```bash
# backend
cd apps/api && uv run pytest && uv run ruff check . && uv run mypy app
# frontend
cd apps/web && pnpm test && pnpm lint && pnpm typecheck && pnpm build
```
Semua cek ini juga dijalankan otomatis oleh GitHub Actions (`.github/workflows/ci.yml`).

## Keamanan

- File `.env` / `.env.local` berisi rahasia dan **tidak pernah di-commit** (sudah di `.gitignore`).
- Kunci rahasia (Supabase service-role, OpenAI) **hanya** di backend. Frontend hanya memakai nilai publik `NEXT_PUBLIC_*`.
- Error dari backend tidak pernah membocorkan detail internal ke browser; detailnya ada di log server dengan `request_id`.
