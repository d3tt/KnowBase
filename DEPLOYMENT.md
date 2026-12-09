# Deployment KnowBase

Arsitektur produksi:

| Bagian | Layanan | Catatan |
|---|---|---|
| Frontend (`apps/web`) | **Vercel** | Next.js, hanya memakai kunci publik (`NEXT_PUBLIC_*`) |
| Backend (`apps/api`) | **Vercel** (FastAPI, region `sin1`) | `INGEST_MODE=inline`; alternatif: Render/Docker (`render.yaml`) |
| Database, Auth, Storage | **Supabase** `knowbase` (`wzfrekxgaawigchvnomw`, Singapura) | Migrasi di `supabase/migrations/` sudah diterapkan |
| AI | **OpenAI** | `CHAT_MODEL`, `EMBEDDING_MODEL` dari env |

URL produksi: web `https://knowbase-lemon.vercel.app`, API `https://knowbase-api.vercel.app`.

Backend di Vercel tidak punya proses yang hidup terus, jadi worker thread diganti **mode inline**: setelah unggah,
proses ulang, atau saat daftar dokumen masih berisi dokumen "menunggu", antrean diproses sebagai background task
(maks. 300 detik per request). Antrean tetap di database, jadi dokumen yang terputus diproses lagi otomatis.
Batasan: Vercel Functions membatasi body request ±4,5 MB, sehingga `MAX_UPLOAD_MB=4` (dan
`NEXT_PUBLIC_MAX_UPLOAD_MB=4` di frontend). Untuk file sampai 20 MB, pakai jalur Docker/Render di bawah.

## 1. Supabase

1. Migrasi: semua file di `supabase/migrations/` (sudah diterapkan lewat konektor Supabase).
2. Role database `knowbase_api` (tanpa `BYPASSRLS`, hak minimum) dipakai backend. Set password-nya:
   ```sql
   alter role knowbase_api with password '<password-acak-panjang>';
   ```
3. `DATABASE_URL` memakai **Session pooler** (IPv4; host langsung `db.*.supabase.co` hanya IPv6):
   Supabase → **Connect** → *Session pooler*, lalu ganti user menjadi `knowbase_api.wzfrekxgaawigchvnomw`:
   ```
   postgresql://knowbase_api.wzfrekxgaawigchvnomw:<password>@aws-1-ap-southeast-1.pooler.supabase.com:5432/postgres
   ```
4. **Authentication → URL Configuration**:
   - Site URL: URL Vercel produksi, mis. `https://knowbase-xxx.vercel.app`
   - Redirect URLs: `https://knowbase-xxx.vercel.app/**`
5. **Settings → API Keys**: salin *secret key* (`sb_secret_...`) untuk backend. Jangan pernah taruh di frontend.
6. Email: SMTP bawaan Supabase dibatasi beberapa email/jam. Untuk banyak pengguna, pasang SMTP sendiri
   (Authentication → Emails → SMTP).

## 2. Backend di Vercel (dipakai)

Project `knowbase-api`, root `apps/api`, framework FastAPI, region fungsi `sin1` (dekat database).
Env: `APP_ENV=production`, `CORS_ORIGINS`, `DATABASE_URL` (sensitive, Session pooler `aws-1-ap-southeast-1`),
`SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY` (sensitive), `OPENAI_API_KEY` (sensitive),
`AI_PROVIDER=openai`, `CHAT_MODEL`, `EMBEDDING_MODEL`, `INGEST_MODE=inline`, `RUN_WORKER=false`,
`MAX_UPLOAD_MB=4`, `DB_POOL_SIZE=2`.

Deployment Protection (Vercel Authentication) harus **Only Preview Deployments** di kedua project; kalau tidak,
browser pengguna diblokir sebelum mencapai aplikasi.

## 2b. Alternatif: backend di Render (Docker)

1. Render → **New → Blueprint** → pilih repo `d3tt/KnowBase` → Render membaca `render.yaml`.
2. Isi variabel rahasia (`sync: false`): `DATABASE_URL`, `SUPABASE_SECRET_KEY`, `OPENAI_API_KEY`,
   `CORS_ORIGINS` (URL Vercel, tanpa `/` di akhir).
3. Setelah deploy, cek `https://<nama>.onrender.com/health` → `{"status":"ok", ...}`.

Catatan paket gratis Render: layanan tidur setelah ~15 menit tanpa trafik; request pertama butuh ±1 menit.
Dokumen yang diunggah tetap diproses begitu layanan bangun (antrean disimpan di database).

Pengaman produksi (aplikasi menolak start bila salah konfigurasi): `AI_PROVIDER=fake`, `STORAGE_BACKEND=local`,
atau `CORS_ORIGINS` kosong/`*` tidak diizinkan saat `APP_ENV=production`. `/docs` dimatikan di produksi.

## 3. Frontend di Vercel

- Root directory: `apps/web`, framework Next.js, package manager pnpm.
- Environment variables (Production):
  - `NEXT_PUBLIC_API_URL` = URL Render
  - `NEXT_PUBLIC_SUPABASE_URL` = `https://wzfrekxgaawigchvnomw.supabase.co`
  - `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` = `sb_publishable_...` (kunci publik, aman di browser)
- CI menjalankan `pnpm check:secrets` untuk memastikan tidak ada rahasia backend di bundle.

## 4. Verifikasi produksi (smoke test)

1. `GET /health` backend → 200.
2. Daftar akun baru → konfirmasi email → masuk dashboard.
3. Unggah `samples/` PDF → status berubah *Diproses* → *Siap*.
4. Tanya di Chat → jawaban dengan sitasi `[n]` yang bisa diklik; pertanyaan di luar dokumen → "tidak cukup informasi".
5. Akun kedua (organisasi lain) tidak melihat dokumen akun pertama.
6. Jalankan evaluasi dengan OpenAI sungguhan untuk kalibrasi `RAG_MIN_SIMILARITY`:
   `cd apps/api && uv run python -m app.eval.run` (butuh `DATABASE_URL` + `OPENAI_API_KEY`).
